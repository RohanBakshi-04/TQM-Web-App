# HMS Task Dependencies & Recurring Task Management

## 1. Task Dependency Management
Complex operational workflows frequently require strict ordering (e.g. plaster curing before painting, power disconnect before electrical maintenance):

### Relationship Types
- `Finish_To_Start` (Default): Task B cannot start until Task A transitions to `Completed`, `Verified`, or `Closed`.
- `Start_To_Start`: Task B cannot start until Task A has moved to `In_Progress`.
- `Parent_Child`: Hierarchical grouping where the parent cannot close until all subtasks finish.
- `Related`: Informational link without execution blocking.

### Cycle Detection Algorithm (DAG)
When a dependency is submitted (`task_id` depends on `prerequisite_task_id`), the engine executes breadth-first traversal:
1. Initialize queue with `prerequisite_task_id`.
2. Inspect prerequisites recursively.
3. If `task_id` is encountered at any hop, reject with `HTTPException 400: Circular task dependency detected`.

### Supervisor Overrides
If an unexpected operational condition requires bypassing a non-critical prerequisite:
- An authorized supervisor submits `/api/v1/tasks/{id}/dependencies/{prereq_id}/override`.
- The dependency record is stamped with `override_reason`, `override_by_user_id`, and `override_at`.
- The task is immediately unblocked while maintaining full audit transparency.

---

## 2. Idempotent Recurring Task Generator
Operational activities (e.g. daily dining hall sanitization, weekly water filter checks, monthly fire extinguisher testing) are configured in `recurring_task_definitions`:
- Supports frequencies: `Daily`, `Weekly`, `Monthly`, and `Custom`.
- Days of week (e.g. `MON,WED,FRI`) and specific days of month.
- Idempotency guard: `(last_generated_at IS NULL OR DATE(last_generated_at) < CURRENT_DATE)`. Multiple calls to the generator on the same day never produce duplicate tasks.
- Future generation cap: Generates tasks strictly on schedule without pre-populating infinite future records.
