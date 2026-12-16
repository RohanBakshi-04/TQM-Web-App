# HMS Job Retry and Failure Handling Guide
**Document**: JOB_RETRY_AND_FAILURE_HANDLING.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. Retry Policies & Exponential Backoff

Every job submission can configure its own retry policy:
- `max_retries`: Maximum execution attempts allowed before dead-lettering (default: 3).
- `retry_delay_sec`: Base delay for the first retry in seconds (default: 30s).
- `backoff_factor`: Multiplier applied per failure attempt (default: 2.0).

### Delay Formula
$$\text{Delay} = \text{retry\_delay\_sec} \times (\text{backoff\_factor})^{(\text{attempt} - 1)}$$

For example, with default parameters (base: 30s, factor: 2.0):
- **Attempt 1 Failure**: Delay = $30 \times 2^0 = 30\text{s}$
- **Attempt 2 Failure**: Delay = $30 \times 2^1 = 60\text{s}$
- **Attempt 3 Failure**: Delay = $30 \times 2^2 = 120\text{s}$
- **Attempt 4 Failure**: Retries exhausted $\rightarrow$ Transition to **Dead Letter** queue.

---

## 2. Non-Retryable Operations Safeguard

Handlers performing stateful external financial charges or irreversible database deletions MUST NOT be blindly retried automatically. Handlers inspect error classifications:
- **Transient Network / Lock Contention**: Retryable with backoff.
- **Validation / Integrity Rejection**: Non-retryable $\rightarrow$ Immediate transition to DLQ.
