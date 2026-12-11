# Entity relationships

```mermaid
erDiagram
  User ||--o{ OrganizationMember : joins
  Organization ||--o{ OrganizationMember : has
  OrganizationMember ||--o{ MemberRole : receives
  Role ||--o{ MemberRole : grants
  Role ||--o{ RolePermission : defines
  Permission ||--o{ RolePermission : included
  User ||--o{ Session : authenticates
  Organization ||--o{ Department : contains
  Department ||--o{ DepartmentMembership : includes
  OrganizationMember ||--o{ DepartmentMembership : belongs
  Organization ||--o{ Team : contains
  Team ||--o{ TeamMembership : includes
  OrganizationMember ||--o{ TeamMembership : joins
  FormDefinition ||--|{ FormVersion : versions
  FormVersion ||--o{ FormSubmission : validates
  WorkflowDefinition ||--|{ WorkflowVersion : versions
  WorkflowVersion ||--|{ ActivityDefinition : contains
  WorkflowVersion ||--o{ TransitionDefinition : connects
  WorkflowVersion ||--o{ WorkflowInstance : executes
  BusinessRequest ||--o| WorkflowInstance : starts
  BusinessRequest ||--|| PurchaseRequestDetail : describes
  BusinessRequest ||--o{ RequestStatusHistory : records
  WorkflowInstance ||--o{ TaskInstance : contains
  TaskInstance ||--|| TaskAssignment : assigned
  TaskInstance ||--o| ApprovalDecision : decided
  WorkflowInstance ||--o{ ExecutionEvent : records
  OrganizationMember ||--o{ Notification : receives
```

Users also have one profile and one optional user preference row. Members have optional notification preferences. A request has an optional form submission while draft; submission becomes mandatory before execution begins. A task's activity key is validated against its instance's exact workflow version by a database trigger. Transition endpoints are validated before persistence and projected into relational transition rows when publishing.

A department has zero or one parent and zero or one designated manager. A reporting employee has at most one manager; a manager can have many reports. Both hierarchies reject cycles.
