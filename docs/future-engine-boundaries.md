# Future engine boundaries

V0.1 contains no general workflow execution engine. The fixed approval use case in `modules/requests/service.py` will become a business adapter to an independent engine. `app/engine/ports.py` defines immutable recorded input and protocol boundaries without FastAPI, SQLAlchemy or UI dependencies.

| Future component | Expected input / output |
| --- | --- |
| Definition engine | Immutable version → validated domain definition |
| Graph compiler | Definition → executable DAG and validation diagnostics |
| Rule evaluator | Recorded facts → deterministic branch decisions |
| State machines | Current workflow/task state + event → valid next state |
| Dependency scheduler | Completed dependencies → ready activities |
| Assignment engine | Organization snapshot and activity policy → eligible assignee |
| Timer/retry/escalation | Persisted deadlines + clock → due commands |
| Durable execution/recovery | Ordered inputs + checkpoints → idempotent committed effects |
| Simulation | Recorded inputs + virtual clock → deterministic isolated predictions |

A worker will run independently from the API, consume persisted commands, claim execution leases in PostgreSQL, apply domain transitions, and commit state/events/outbox records atomically. The API will submit commands rather than schedule work in memory. PostgreSQL remains the storage engine.

Every external business effect will need an idempotency key and transactional outbox transport. Recovery must distinguish replayable state transitions from non-repeatable side effects. Versions and recorded inputs must remain immutable. A real-time clock and isolated virtual-time clock must be explicit inputs; simulation must never trigger actual effects.

DAGs, conditional branches, parallel gateways, synchronization joins, automatic tasks, timers, retry policies, crash recovery, deterministic replay and simulation are future work. Compensation and subprocesses follow progressively. WebSocket subscriptions can project committed events later; there is no real-time WebSocket feature in V0.1. No third-party engine replaces this future design.
