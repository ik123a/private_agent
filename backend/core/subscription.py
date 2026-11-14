"""Subscription entitlement and metered cloud tokens.

The rule that makes a subscription acceptable on a local-first product:

    You never charge rent on software the user already has.

The one-time licence owns the software. The subscription owns the things that
genuinely cost money every month: cloud burst inference, model-pack updates,
and skill maintenance. Cancel the subscription and the app keeps working
exactly as it did — you lose the burst and the updates, nothing else.

That single constraint is why this module never returns "denied". It returns
"local", which is a fully functional state.

Leases
    The server issues a signed, expiring entitlement lease. The client trusts it
    until expiry, so a laptop on a plane keeps its paid features for a week.
    Past expiry with no network the client degrades to `local`, never to broken.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from backend.core.credentials import load_settings
from backend.core.licensing import fingerprint

# Public by design: the lease secret ships in the binary. It stops a user from
# typing "plan=agency" into the cache file, which is the only thing it needs to
# stop. Real enforcement is server-side balances.
LEASE_SECRET = b"REPLACE-WITH-32-RANDOM-BYTES-BEFORE-SHIPPING"
LEASE_DAYS = 7

DEFAULT_BILLING = "https://billing.privateagent.local"

PLANS = {
    "local": {"tokens": 0, "agents": 4, "seats": 1},
    "live": {"tokens": 2_000_000, "agents": 16, "seats": 1},
    "studio": {"tokens": 15_000_000, "agents": 32, "seats": 5},
    "agency": {"tokens": 60_000_000, "agents": 64, "seats": 25},
}

# Shown to the user next to the retry button. The margin lives in this table.
TOKEN_PRICE_NOTE = "~$0.002 per 1k tokens, billed against your monthly pot"


@dataclass
class Entitlement:
    plan: str = "local"
    status: str = "active"
    period_end: int = 0
    tokens_remaining: int = 0
    tokens_reset_at: int = 0
    lease_expires: int = 0
    features: list = field(default_factory=list)

    def active(self) -> bool:
        """True when the paid surface should be available."""
        if self.plan == "local":
            return False
        if time.time() > self.lease_expires:
            return False
        return self.status in ("active", "trialing", "past_due")

    def can_burst(self, tokens: int = 1) -> bool:
        return self.active() and self.tokens_remaining >= tokens

    def caps(self) -> dict:
        return dict(PLANS.get(self.plan, PLANS["local"]))

    def to_dict(self) -> dict:
        return {
            "plan": self.plan, "status": self.status,
            "period_end": self.period_end,
            "tokens_remaining": self.tokens_remaining,
            "tokens_reset_at": self.tokens_reset_at,
            "lease_expires": self.lease_expires,
            "features": list(self.features),
        }


# --- lease signing -----------------------------------------------------------

def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _mac(payload: str) -> str:
    return _b64(hmac.new(LEASE_SECRET, payload.encode(), hashlib.sha256).digest())[:32]


def sign_lease(entitlement: Entitlement, machine: str) -> str:
    entitlement.lease_expires = int(time.time()) + LEASE_DAYS * 86400
    body = _b64(json.dumps({**entitlement.to_dict(), "machine": machine},
                           separators=(",", ":")).encode())
    return f"{body}.{_mac(body)}"


def verify_lease(token: str, machine: str) -> Entitlement | None:
    """Return the entitlement if the lease is authentic, else None."""
    if not token or "." not in token:
        return None
    body, _, signature = token.rpartition(".")
    if not hmac.compare_digest(_mac(body), signature):
        return None
    try:
        data = json.loads(_unb64(body))
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict) or data.get("machine") != machine:
        return None
    return Entitlement(
        plan=str(data.get("plan", "local")),
        status=str(data.get("status", "active")),
        period_end=int(data.get("period_end", 0)),
        tokens_remaining=int(data.get("tokens_remaining", 0)),
        tokens_reset_at=int(data.get("tokens_reset_at", 0)),
        lease_expires=int(data.get("lease_expires", 0)),
        features=list(data.get("features", [])),
    )


# --- client ------------------------------------------------------------------

class SubscriptionClient:
    """Caches the lease on disk so the paid surface survives being offline."""

    def __init__(self, server: str | None = None, machine: str | None = None,
                 cache_path: Path | None = None, licence_key: str = ""):
        settings = load_settings()
        self.server = (server or settings.get("settingBillingServer")
                       or DEFAULT_BILLING).rstrip("/")
        self.machine = machine or fingerprint()
        self.cache_path = cache_path or (Path.home() / ".private_agent" / "entitlement")
        self.licence_key = licence_key or str(settings.get("settingLicenceKey", ""))
        self._cached: Entitlement | None = None

    # --- lease handling ------------------------------------------------------

    def _read_lease(self) -> Entitlement | None:
        try:
            token = self.cache_path.read_text(encoding="utf-8").strip()
        except OSError:
            return None
        return verify_lease(token, self.machine)

    def _write_lease(self, token: str) -> None:
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(token, encoding="utf-8")
        except OSError:
            pass

    def entitlement(self, refresh: bool = False) -> Entitlement:
        """Current entitlement. Never raises, never returns None."""
        if not refresh and self._cached is not None:
            if self._cached.lease_expires > time.time():
                return self._cached

        cached = self._read_lease()
        if not refresh:
            # A valid lease is authoritative while offline.
            if cached is not None and cached.lease_expires > time.time():
                self._cached = cached
                return cached
            return cached or Entitlement(plan="local")

        fetched = self._fetch_lease()
        return fetched or cached or Entitlement(plan="local")

    def _fetch_lease(self, timeout: float = 5.0) -> Entitlement | None:
        try:
            response = httpx.post(f"{self.server}/v1/entitlement",
                                  json={"machine": self.machine,
                                        "licence_key": self.licence_key},
                                  timeout=timeout)
            response.raise_for_status()
            token = response.json().get("lease", "")
        except (httpx.HTTPError, ValueError):
            return None

        entitlement = verify_lease(token, self.machine)
        if entitlement is not None:
            self._write_lease(token)
            self._cached = entitlement
        return entitlement

    # --- cloud burst ---------------------------------------------------------

    def can_burst(self) -> bool:
        return self.entitlement().can_burst()

    def reserve(self, tokens: int) -> dict | None:
        """Ask the server to hold tokens before a cloud call.

        Returns the reservation, or None when the user should stay local. A
        failed reservation is not an error — it is the local path.
        """
        if tokens <= 0:
            return None
        try:
            response = httpx.post(f"{self.server}/v1/reserve",
                                  json={"machine": self.machine, "tokens": tokens},
                                  timeout=5.0)
            if response.status_code == 402:
                return None
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            return None

    def settle(self, reservation_id: str, tokens_used: int) -> None:
        """Report actual usage. Overruns are clamped server-side."""
        try:
            httpx.post(f"{self.server}/v1/settle",
                       json={"machine": self.machine,
                             "reservation_id": reservation_id,
                             "tokens_used": max(0, int(tokens_used))},
                       timeout=5.0)
        except (httpx.HTTPError, ValueError):
            pass

    def refresh_balance(self) -> int:
        got = self.entitlement(refresh=True)
        return got.tokens_remaining
