BASE_PERMISSIONS = frozenset(
    {
        "workflows.read",
        "forms.read",
        "requests.create",
        "requests.read",
        "tasks.read",
        "tasks.complete",
        "approvals.decide",
        "executions.read",
    }
)
DESIGN_PERMISSIONS = frozenset({"workflows.create", "workflows.publish", "forms.manage"})
ADMIN_PERMISSIONS = (
    BASE_PERMISSIONS
    | DESIGN_PERMISSIONS
    | frozenset(
        {
            "organizations.manage",
            "users.manage",
            "audit.read",
            "workflows.execute",
            "workflows.cancel",
            "tasks.claim",
        }
    )
)
