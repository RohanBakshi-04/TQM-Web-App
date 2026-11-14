import os
import sys
import time
import subprocess
import asyncio
import random
from datetime import datetime
import psutil
import httpx

from backend.app.services.auth_service import AuthService

ENDPOINTS = [
    ("/api/health", "Health & DB Ping", 3),
    ("/api/v1/dashboard/stats", "Dashboard KPI Aggregation", 2),
    ("/api/v1/search?q=Hostel", "FTS5 Full-Text Search", 2),
    ("/api/v1/admissions/stats/summary", "Admissions Statistics", 2),
    ("/api/v1/allocations", "Room Allocations Index", 2),
    ("/api/v1/mess/menus", "Weekly Mess Menu", 2),
    ("/api/v1/fees/structures", "Fee Structure Breakdown", 2),
    ("/api/v1/medical/opd-visits", "Clinic OPD Visits", 1),
    ("/api/v1/facility/pm-schedules", "Preventive Maintenance", 1),
    ("/api/v1/workflow/grievances", "Grievance Case Records", 1),
]

WEIGHTED_ENDPOINTS = []
for ep, name, weight in ENDPOINTS:
    WEIGHTED_ENDPOINTS.extend([(ep, name)] * weight)

def percentile(data, p):
    if not data:
        return 0.0
    sorted_d = sorted(data)
    idx = (len(sorted_d) - 1) * p
    floor_idx = int(idx)
    ceil_idx = min(floor_idx + 1, len(sorted_d) - 1)
    if floor_idx == ceil_idx:
        return sorted_d[floor_idx]
    return sorted_d[floor_idx] + (sorted_d[ceil_idx] - sorted_d[floor_idx]) * (idx - floor_idx)

async def virtual_user(user_id, base_url, token, duration_s, results_dict, stop_event):
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": f"HMS-LoadStress/2.0 (User-{user_id})"
    }
    limits = httpx.Limits(max_keepalive_connections=100, max_connections=300)
    async with httpx.AsyncClient(base_url=base_url, headers=headers, limits=limits, timeout=15.0) as client:
        await asyncio.sleep(random.uniform(0.005, 0.02))
        while not stop_event.is_set():
            ep, name = random.choice(WEIGHTED_ENDPOINTS)
            t0 = time.perf_counter()
            err = None
            try:
                resp = await client.get(ep)
                lat_ms = (time.perf_counter() - t0) * 1000.0
                success = (resp.status_code == 200)
                if not success:
                    err = f"HTTP {resp.status_code}"
            except Exception as e:
                lat_ms = (time.perf_counter() - t0) * 1000.0
                success = False
                err = str(e)

            results_dict[name]["latencies"].append(lat_ms)
            if success:
                results_dict[name]["success"] += 1
            else:
                results_dict[name]["failures"] += 1
                if err:
                    results_dict[name]["errors"].append(err)

            await asyncio.sleep(random.uniform(0.01, 0.03))

def monitor_system(parent_pid, duration_s, stop_event, metrics_out):
    try:
        parent = psutil.Process(parent_pid)
    except Exception:
        return

    cpu_samples = []
    ram_samples = []
    
    while not stop_event.is_set():
        try:
            children = parent.children(recursive=True)
            procs = [parent] + children
            total_cpu = 0.0
            total_rss_mb = 0.0
            for p in procs:
                try:
                    total_cpu += p.cpu_percent(interval=None)
                    total_rss_mb += p.memory_info().rss / (1024 * 1024)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            cpu_samples.append(total_cpu)
            ram_samples.append(total_rss_mb)
        except Exception:
            pass
        time.sleep(0.5)

    if cpu_samples:
        metrics_out["avg_cpu"] = sum(cpu_samples) / len(cpu_samples)
        metrics_out["max_cpu"] = max(cpu_samples)
    else:
        metrics_out["avg_cpu"] = 0.0
        metrics_out["max_cpu"] = 0.0

    if ram_samples:
        metrics_out["avg_ram_mb"] = sum(ram_samples) / len(ram_samples)
        metrics_out["peak_ram_mb"] = max(ram_samples)
    else:
        metrics_out["avg_ram_mb"] = 0.0
        metrics_out["peak_ram_mb"] = 0.0

async def run_stage(concurrency, duration_s, base_url, token, parent_pid):
    results_dict = {}
    for _, name, _ in ENDPOINTS:
        results_dict[name] = {"latencies": [], "success": 0, "failures": 0, "errors": []}

    metrics_out = {}
    stop_event = asyncio.Event()

    # System monitor thread
    import threading
    mon_stop = threading.Event()
    mon_thread = threading.Thread(target=monitor_system, args=(parent_pid, duration_s, mon_stop, metrics_out))
    mon_thread.start()

    tasks = [
        asyncio.create_task(virtual_user(i, base_url, token, duration_s, results_dict, stop_event))
        for i in range(concurrency)
    ]

    t0 = time.perf_counter()
    await asyncio.sleep(duration_s)
    stop_event.set()
    await asyncio.gather(*tasks)
    actual_duration = time.perf_counter() - t0

    mon_stop.set()
    mon_thread.join()

    # Aggregate
    all_lats = []
    total_reqs = 0
    total_fails = 0
    all_errors = []

    for name in results_dict:
        l = results_dict[name]["latencies"]
        all_lats.extend(l)
        total_reqs += len(l)
        total_fails += results_dict[name]["failures"]
        all_errors.extend(results_dict[name]["errors"])

    return {
        "concurrency": concurrency,
        "duration": actual_duration,
        "total_reqs": total_reqs,
        "total_fails": total_fails,
        "error_rate": (total_fails / total_reqs * 100.0) if total_reqs else 0.0,
        "rps": total_reqs / actual_duration if actual_duration else 0.0,
        "p50": percentile(all_lats, 0.50),
        "mean": sum(all_lats) / len(all_lats) if all_lats else 0.0,
        "p90": percentile(all_lats, 0.90),
        "p95": percentile(all_lats, 0.95),
        "p99": percentile(all_lats, 0.99),
        "max": max(all_lats) if all_lats else 0.0,
        "avg_cpu": metrics_out.get("avg_cpu", 0.0),
        "peak_ram_mb": metrics_out.get("peak_ram_mb", 0.0),
        "endpoint_breakdown": results_dict,
        "errors": all_errors
    }

def main():
    port = 8008
    base_url = f"http://127.0.0.1:{port}"

    print("======================================================================")
    print("HMS STEPPED MULTI-CONCURRENCY STRESS & LOAD SUITE")
    print("======================================================================")
    print(f"Timestamp        : {datetime.now().isoformat()}")
    print(f"Target Server    : Multi-Worker Uvicorn (2 Workers) at {base_url}")
    print(f"Concurrency Tiers: 25, 50, 100, 250 Virtual Users")
    print(f"Hardware Profile : Windows 11 AMD64 (16-thread CPU, 32 GB RAM)")
    print("----------------------------------------------------------------------")

    # Generate token
    user = AuthService.authenticate_user("superadmin@univ.edu", "Password123!")
    token = AuthService.issue_token_pair(user)["access_token"]

    # Start Uvicorn
    server_cmd = [
        sys.executable, "-m", "uvicorn",
        "backend.app.main:app",
        "--port", str(port),
        "--workers", "2",
        "--log-level", "warning"
    ]
    server_proc = subprocess.Popen(server_cmd)

    # Readiness check
    ready = False
    for _ in range(40):
        try:
            r = httpx.get(f"{base_url}/api/health", timeout=1.0)
            if r.status_code == 200:
                ready = True
                print("Uvicorn cluster online and ready.")
                break
        except Exception:
            time.sleep(0.5)

    if not ready:
        print("[!] Uvicorn cluster failed to start.")
        server_proc.terminate()
        return 1

    try:
        # Warm-up phase
        print("\n>>> Phase 0: Warm-up Period (5 seconds steady traffic)...")
        warmup_res = asyncio.run(run_stage(10, 5.0, base_url, token, server_proc.pid))
        print(f"Warm-up complete: {warmup_res['total_reqs']} requests handled, P50={warmup_res['p50']:.2f}ms.")

        stages = [25, 50, 100, 250]
        stage_results = []

        for c in stages:
            print(f"\n>>> Running Concurrency Tier: {c} Virtual Users (15s duration)...")
            res = asyncio.run(run_stage(c, 15.0, base_url, token, server_proc.pid))
            stage_results.append(res)
            print(f"  -> Reqs: {res['total_reqs']} | RPS: {res['rps']:.1f} | Err: {res['error_rate']:.2f}% | P50: {res['p50']:.2f}ms | Mean: {res['mean']:.2f}ms | P95: {res['p95']:.2f}ms | P99: {res['p99']:.2f}ms | Max: {res['max']:.2f}ms | CPU: {res['avg_cpu']:.1f}% | RAM: {res['peak_ram_mb']:.1f}MB")
            time.sleep(2.0) # cooldown between tiers

    finally:
        print("\nShutting down Uvicorn server...")
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()
        print("Server shutdown complete.")

    # Print Summary Table
    print("\n=========================================================================================================================")
    print("STEPPED CONCURRENCY MULTI-WORKER LOAD TEST SUMMARY")
    print("=========================================================================================================================")
    print(f"{'Tier (Users)':<12} | {'Requests':>8} | {'RPS':>7} | {'Err (%)':>7} | {'P50 (ms)':>8} | {'Mean (ms)':>9} | {'P90 (ms)':>8} | {'P95 (ms)':>8} | {'P99 (ms)':>8} | {'Max (ms)':>9} | {'Avg CPU':>7} | {'Peak RAM':>8}")
    print("-" * 121)
    for r in stage_results:
        print(f"{r['concurrency']:<12} | {r['total_reqs']:>8} | {r['rps']:>7.1f} | {r['error_rate']:>7.2f} | {r['p50']:>8.2f} | {r['mean']:>9.2f} | {r['p90']:>8.2f} | {r['p95']:>8.2f} | {r['p99']:>8.2f} | {r['max']:>9.2f} | {r['avg_cpu']:>6.1f}% | {r['peak_ram_mb']:>6.1f}MB")
    print("=========================================================================================================================")

if __name__ == "__main__":
    main()
