"""Shared admission deadline for exact-action approvals, not an execution sandbox."""
import math
import time

APPROVAL_TTL_SECONDS = 15 * 60


def approval_is_current(action, now=None):
    now = time.time() if now is None else now
    issued, expires = action.get('proposed_at'), action.get('expires_at')
    values = (issued, expires, now)
    if not all(type(value) in (int, float) for value in values):
        return False
    try:
        return (all(math.isfinite(value) for value in values)
                and issued <= now < expires and 0 < expires - issued <= APPROVAL_TTL_SECONDS)
    except OverflowError:
        return False
