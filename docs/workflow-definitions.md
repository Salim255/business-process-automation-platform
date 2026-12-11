# Workflow definitions

```mermaid
flowchart LR
  Definition[Workflow definition] --> Draft[Version 1 draft]
  Draft --> Published[Version 1 published / immutable]
  Published --> InstanceA[Execution A]
  Published --> InstanceB[Execution B]
  Published --> Revision[Version 2 draft]
  Revision --> Published2[Version 2 published]
```

Create a workflow with a published form. Its structured editor allows activity labels/types/order and explicit transition endpoints. Validation requires unique activity keys, exactly one start, at least one end, existing endpoints, no duplicate transitions, and department-manager assignment for human activities.

The only publishable executable template in V0.1 has exactly three ordered activities: Start, Approval, End, with two matching sequential transitions. The approval is assigned to the employee's designated department manager at submission. Human task types and other valid structures may be stored as drafts but are not claimed executable.

Publishing projects activities/transitions into relational rows. Published versions remain unchanged when revisions are created. Archival prevents new submissions, including drafts waiting to be submitted, while preserving historical execution evidence.

API detail/edit URLs use **version IDs**. Version-history and archival URLs use **definition IDs**. UI routes `/workflows/:id` and `/forms/:id` use version IDs; their detail payload includes the parent definition ID.
