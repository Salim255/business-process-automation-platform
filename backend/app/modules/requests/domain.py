from app.core.errors import require

TRANSITIONS = {
    "draft": {"submitted", "cancelled"},
    "submitted": {"under_review"},
    "under_review": {"approved", "rejected", "cancelled"},
}


def transition(current, target):
    require(target in TRANSITIONS.get(current, set()), f"Cannot change {current} to {target}", 409)
    return target


def decision_allowed(status, requester, assignee, actor, outcome, reason):
    require(status == "pending", "Task has already been completed", 409)
    require(actor == assignee, "This task is assigned to another manager", 403)
    require(actor != requester, "Self-approval is prohibited", 403)
    require(outcome in ("approved", "rejected"), "Invalid decision")
    require(outcome != "rejected" or bool(reason.strip()), "A rejection reason is required")
