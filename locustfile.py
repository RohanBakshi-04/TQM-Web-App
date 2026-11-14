from locust import HttpUser, task, between

class HMSLoadTestUser(HttpUser):
    wait_time = between(0.01, 0.05)

    @task(3)
    def test_health(self):
        self.client.get("/api/health", name="/api/health")

    @task(2)
    def test_dashboard_kpi(self):
        self.client.get("/api/v1/dashboard/stats", name="/api/v1/dashboard/stats")

    @task(2)
    def test_search(self):
        self.client.get("/api/v1/search?q=Hostel", name="/api/v1/search")

    @task(2)
    def test_admissions_summary(self):
        self.client.get("/api/v1/admissions/stats/summary", name="/api/v1/admissions/stats/summary")

    @task(2)
    def test_allocations(self):
        self.client.get("/api/v1/allocations", name="/api/v1/allocations")

    @task(2)
    def test_mess_menus(self):
        self.client.get("/api/v1/mess/menus", name="/api/v1/mess/menus")

    @task(2)
    def test_fees_structures(self):
        self.client.get("/api/v1/fees/structures", name="/api/v1/fees/structures")

    @task(1)
    def test_medical_opd(self):
        self.client.get("/api/v1/medical/opd-visits", name="/api/v1/medical/opd-visits")

    @task(1)
    def test_pm_schedules(self):
        self.client.get("/api/v1/facility/pm-schedules", name="/api/v1/facility/pm-schedules")

    @task(1)
    def test_grievances(self):
        self.client.get("/api/v1/workflow/grievances", name="/api/v1/workflow/grievances")
