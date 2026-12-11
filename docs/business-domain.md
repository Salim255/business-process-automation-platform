# Business domain

An **organization** is a company workspace. A **member** connects a user account to that organization. Roles belong to that membership, so a person can be administrator in one company and employee in another.

A **department** is a business unit. Its designated manager receives purchase approval tasks. The manager must be an active organization member with a manager or administrator role. Department membership controls which departments an employee can use for requests. A **team** is a separate grouping of people. A **reporting relationship** records who reports to whom; it does not override the department manager used in the fixed approval scenario.

A **form definition** names a reusable information collection. Its **versions** describe fields. A **submission** stores validated values and the exact published version used.

A **workflow definition** names a process. A **workflow version** describes its activities and connections. An **instance** is one actual execution. A **task** is one person's work in that execution. A **decision** records the approval outcome, actor, time and explanation.

A purchase **request** expresses a business need, amount and justification. Approval authorizes the business request; it makes no purchase or transfer. Rejection is a normal business result, so the instance completes with a rejected outcome rather than failing technically.

An **audit event** records application administration and business actions. An **execution event** belongs to a specific process instance. Both are append-only and carry correlation identifiers.
