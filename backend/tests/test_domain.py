import pytest

from app.core.errors import BusinessError
from app.modules.definitions.domain import FormSchema, WorkflowSchema, validate_values
from app.modules.requests.domain import decision_allowed, transition

SCHEMA = {
    "fields": [
        {"key": "item", "label": "Item", "type": "short_text", "required": True, "max_length": 50},
        {"key": "quantity", "label": "Quantity", "type": "integer", "minimum": 1, "maximum": 10},
        {
            "key": "category",
            "label": "Category",
            "type": "select",
            "options": ["hardware", "software"],
        },
        {"key": "cost", "label": "Cost", "type": "decimal", "minimum": 0},
    ]
}


def test_valid_form():
    assert (
        validate_values(
            SCHEMA, {"item": "Laptop", "quantity": 1, "category": "hardware", "cost": "1200.00"}
        )["cost"]
        == "1200.00"
    )


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"item": "Laptop", "category": "other"},
        {"item": "Laptop", "quantity": 0},
        {"item": "Laptop", "quantity": 1.2},
        {"item": "Laptop", "cost": "NaN"},
        {"item": "Laptop", "unknown": 1},
        {"item": "x" * 51},
    ],
)
def test_invalid_form(values):
    with pytest.raises(BusinessError):
        validate_values(SCHEMA, values)


def test_unique_fields():
    with pytest.raises(BusinessError):
        FormSchema.model_validate({"fields": [SCHEMA["fields"][0]] * 2})


@pytest.mark.parametrize(
    "current,target",
    [("approved", "under_review"), ("draft", "approved"), ("cancelled", "submitted")],
)
def test_state_invariants(current, target):
    with pytest.raises(BusinessError):
        transition(current, target)


@pytest.mark.parametrize(
    "status,requester,assignee,actor,outcome,reason",
    [
        ("completed", "a", "b", "b", "approved", ""),
        ("pending", "a", "b", "c", "approved", ""),
        ("pending", "a", "a", "a", "approved", ""),
        ("pending", "a", "b", "b", "rejected", "  "),
    ],
)
def test_decision_invariants(status, requester, assignee, actor, outcome, reason):
    with pytest.raises(BusinessError):
        decision_allowed(status, requester, assignee, actor, outcome, reason)


def test_graph_invalid_endpoint():
    with pytest.raises(BusinessError):
        WorkflowSchema.model_validate(
            {
                "activities": [
                    {"key": "start", "type": "start", "label": "Start"},
                    {"key": "end", "type": "end", "label": "End"},
                ],
                "transitions": [{"source": "start", "target": "missing"}],
            }
        )
