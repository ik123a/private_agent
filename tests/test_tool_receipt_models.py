import pytest
from pydantic import ValidationError

from backend.core.tool_receipts import (
    ToolFailure,
    ToolReceipt,
    output_digest,
    validate_verified_output,
)


def receipt(**changes):
    values = {
        "run_id": "run-1",
        "action_id": "action-1",
        "tool": "browser.open",
        "arguments_digest": "a" * 64,
        "attempt_id": "attempt-1",
        "outcome": "DISPATCHED",
        "started_at": 100,
    }
    values.update(changes)
    return values


def test_receipt_accepts_dispatched_and_successful_states():
    dispatched = ToolReceipt.model_validate(receipt())
    assert dispatched.attempt_count == 1
    assert dispatched.finished_at is None

    succeeded = ToolReceipt.model_validate(
        receipt(
            outcome="SUCCEEDED",
            finished_at=101.5,
            verified=True,
            output_digest="b" * 64,
        )
    )
    assert succeeded.verified is True


@pytest.mark.parametrize(
    "changes",
    [
        {"verified": "false"},
        {"outcome": "SUCCEEDED", "finished_at": 101, "verified": 1, "output_digest": "b" * 64},
        {"outcome": "SUCCEEDED", "finished_at": 101, "verified": True},
        {"outcome": "FAILED_NO_EFFECT", "finished_at": 101, "failure": {"category": "execution", "code": "failed", "uncertain": True}},
        {"outcome": "FAILED_NO_EFFECT", "finished_at": 101, "verified": True, "failure": {"category": "execution", "code": "failed"}},
        {"outcome": "UNCERTAIN", "finished_at": 101, "failure": {"category": "execution", "code": "unknown"}},
        {"outcome": "DISPATCHED", "finished_at": 101},
        {"started_at": True},
        {"started_at": float("nan")},
        {"started_at": float("inf")},
        {"started_at": 10**400},
        {"finished_at": 99},
        {"attempt_count": True},
        {"arguments_digest": "not-a-digest"},
        {"unexpected": "extra"},
    ],
)
def test_receipt_rejects_invalid_fields_and_state_combinations(changes):
    with pytest.raises(ValidationError):
        ToolReceipt.model_validate(receipt(**changes))


def test_failure_is_bounded_and_uncertainty_cannot_be_retryable():
    assert ToolFailure(category="validation", code="bad_input").retryable is False
    with pytest.raises(ValidationError):
        ToolFailure(category="execution", code="x" * 129)
    with pytest.raises(ValidationError):
        ToolFailure(category="interrupted", code="lost", uncertain=True, retryable=True)


@pytest.mark.parametrize("value", [False, "true", 1, None, [], {"verified": 1}])
def test_output_requires_actual_boolean_verified_true(value):
    with pytest.raises(ValueError):
        validate_verified_output({"verified": value})


def test_verified_output_is_json_finite_and_not_mutated():
    payload = {"verified": True, "nested": [1, {"value": "ok"}]}
    original = {"verified": True, "nested": [1, {"value": "ok"}]}
    result = validate_verified_output(payload)
    assert result is payload
    assert payload == original
    with pytest.raises(ValueError):
        validate_verified_output({"verified": True, "number": float("nan")})


def test_verified_output_rejects_payloads_that_cannot_be_canonicalized():
    with pytest.raises(ValueError):
        validate_verified_output({"verified": True, 1: "integer key"})

    deeply_nested = {"verified": True}
    child = deeply_nested
    for _ in range(1200):
        nested = {}
        child["next"] = nested
        child = nested
    with pytest.raises(ValueError):
        validate_verified_output(deeply_nested)
    with pytest.raises(ValueError):
        output_digest(deeply_nested)


def test_output_digest_is_canonical_and_requires_verified_payload():
    left = {"verified": True, "b": 2, "a": {"y": 1, "x": 0}}
    right = {"a": {"x": 0, "y": 1}, "b": 2, "verified": True}
    assert output_digest(left) == output_digest(right)
    assert len(output_digest(left)) == 64
    with pytest.raises(ValueError):
        output_digest({"verified": "true"})
