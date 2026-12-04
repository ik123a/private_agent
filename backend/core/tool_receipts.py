"""Strict, pure models for recording tool execution receipts.

A receipt records what happened during tool execution; it does not establish
that the tool output is a semantic fact or that a user goal was verified.
"""

import hashlib
import json
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator, model_validator


class ToolFailure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["validation", "execution", "interrupted", "verification"]
    code: str = Field(min_length=1, max_length=128)
    retryable: StrictBool = False
    uncertain: StrictBool = False

    @field_validator("code")
    @classmethod
    def code_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("code must be non-empty")
        return value

    @model_validator(mode="after")
    def uncertain_failure_is_not_retryable(self):
        if self.uncertain and self.retryable:
            raise ValueError("uncertain failures cannot be retryable")
        return self


class ToolReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(min_length=1, max_length=256)
    action_id: str = Field(min_length=1, max_length=256)
    tool: str = Field(min_length=1, max_length=256)
    arguments_digest: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    attempt_id: str = Field(min_length=1, max_length=256)
    attempt_count: StrictInt = Field(default=1, ge=1, le=1000)
    outcome: Literal["DISPATCHED", "SUCCEEDED", "FAILED_NO_EFFECT", "UNCERTAIN"]
    started_at: float
    finished_at: float | None = None
    verified: StrictBool = False
    output_digest: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    failure: ToolFailure | None = None

    @field_validator("run_id", "action_id", "tool", "attempt_id")
    @classmethod
    def identifiers_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value must be non-empty")
        return value

    @field_validator("started_at", "finished_at", mode="before")
    @classmethod
    def timestamp_is_finite_number(cls, value):
        if value is None:
            return value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("timestamp must be a finite number")
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False
        if not finite:
            raise ValueError("timestamp must be a finite number")
        if value < 0:
            raise ValueError("timestamp must be non-negative")
        return value

    @model_validator(mode="after")
    def state_fields_are_consistent(self):
        if self.finished_at is not None and self.finished_at < self.started_at:
            raise ValueError("finished_at cannot precede started_at")

        if self.outcome == "DISPATCHED":
            if self.finished_at is not None or self.verified or self.output_digest is not None or self.failure is not None:
                raise ValueError("dispatched receipts must be unfinished and have no result")
            return self

        if self.finished_at is None:
            raise ValueError("terminal receipts require finished_at")
        if self.outcome == "SUCCEEDED":
            if not self.verified or self.output_digest is None or self.failure is not None:
                raise ValueError("successful receipts require verified output and no failure")
            return self

        if self.verified or self.output_digest is not None or self.failure is None:
            raise ValueError("failed receipts require an unverified failure and no output digest")
        expected_uncertain = self.outcome == "UNCERTAIN"
        if self.failure.uncertain is not expected_uncertain:
            raise ValueError("failure uncertainty must match the receipt outcome")
        return self


def _ensure_max_json_depth(value, max_depth: int = 512) -> None:
    """Reject excessively nested containers so depth limits hold across Python versions."""
    stack = [(value, 0)]
    while stack:
        current, depth = stack.pop()
        if depth > max_depth:
            raise ValueError("tool output exceeds maximum nesting depth")
        if isinstance(current, dict):
            for child in current.values():
                if isinstance(child, (dict, list, tuple)):
                    stack.append((child, depth + 1))
        elif isinstance(current, (list, tuple)):
            for child in current:
                if isinstance(child, (dict, list, tuple)):
                    stack.append((child, depth + 1))


def validate_verified_output(output: dict) -> dict:
    """Require an explicitly verified JSON payload and return it unchanged."""
    if not isinstance(output, dict):
        raise ValueError("tool output must be a dictionary")
    if output.get("verified") is not True:
        raise ValueError("tool output must contain verified=True")
    _ensure_max_json_depth(output)
    try:
        json.dumps(output, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError("tool output must contain finite JSON data") from exc
    return output


def output_digest(output: dict) -> str:
    """Return a deterministic SHA-256 digest for verified JSON output."""
    validate_verified_output(output)
    try:
        canonical = json.dumps(output, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError("tool output must contain finite JSON data") from exc
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
