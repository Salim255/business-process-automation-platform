# Purchase approval

```mermaid
sequenceDiagram
  participant E as Employee
  participant API as Application service
  participant DB as PostgreSQL
  participant M as Department manager
  E->>API: Submit purchase draft
  API->>DB: Lock request; validate form, workflow, department and manager
  API->>DB: Save submission, instance, task, assignment, history and notification
  API-->>E: Under review
  M->>API: Approve or reject assigned task
  API->>DB: Lock task and request; check pending and assignee
  API->>DB: Save one decision; complete task, request and instance
  API->>DB: Append events and requester notification
  API-->>M: Completed with approved/rejected outcome
```

A request starts as a draft. The requester can edit only drafts, with an expected version number. Submission validates all custom fields and the active published workflow, resolves an active eligible manager, prevents self-approval, creates the exact form submission and starts execution in one transaction. No missing-manager submission can create an unassigned task.

```mermaid
stateDiagram-v2
  [*] --> pending: valid request submitted and manager assigned
  pending --> completed: approved or rejected
  pending --> cancelled: requester cancels request
  completed --> [*]
  cancelled --> [*]
```

Request states: draft → submitted → under review → approved/rejected. Submitted is an intermediate history state within the same transaction. The requester may cancel a draft or an under-review request; decisions on cancelled tasks fail. There is no cancellation after a completed decision. Submission and decisions are not editable later.

Every decision checks identity, organization, actual assignment, pending status and requester identity. Rejection requires a reason. `FOR UPDATE` serialization plus a unique task decision constraint prevents both duplicate and conflicting concurrent decisions. Unauthorized callers cannot reassign or decide another manager's task. Reassignment is not exposed in V0.1.

```mermaid
flowchart TD
  Submit[request.submitted] --> Start[workflow.started]
  Start --> Task[task.created]
  Task --> Assign[task.assigned]
  Assign --> Decide[approval.approved or approval.rejected]
  Decide --> Complete[task.completed]
  Complete --> Request[request.approved or request.rejected]
  Request --> End[workflow.completed]
```

Execution events share a correlation UUID per business transaction. Audit records are separate. The timeline reads actual event rows. Rejection completes the workflow with a rejected business outcome; it is not an engine failure.
