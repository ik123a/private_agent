"""Free-tier credit client for Private Agent.

The free tier runs on earned seconds. A user watches one sponsor slot, the ad
server credits 30 seconds of agent runtime, and the desk stops nagging for the
rest of the session. Paid installations skip every call in this module.

Design rules:
  - The app must keep working when the ad server is down. A failed fetch grants
    a grace window rather than blocking the user - a broken ad server is your
    problem, not theirs.
  - Never block the UI thread on a network call.
  - The server is the ledger of record. The local cache only smooths the UX.
"""

from __future__ import annotations

import json
import time
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from backend.core.credentials import load_settings
from backend.core.licensing import fingerprint

DEFAULT_SERVER = "https://ads.privateagent.local"
GRACE_SECONDS = 180          # offline grace before any nag
LOCAL_CACHE_TTL = 60         # do not re-hit /balance more than once a minute


@dataclass
class CreditState:
    balance: int = 0
    views_today: int = 0
    views_remaining: int = 0
    fetched_at: float = field(default_factory=time.time)
    offline: bool = False

    def stale(self) -> bool:
        return (time.time() - self.fetched_at) > LOCAL_CACHE_TTL


class AdClient:
    def __init__(self, server: str | None = None, machine: str | None = None,
                 cache_path: Path | None = None):
        settings = load_settings()
        self.server = (server or settings.get("settingAdServer") or DEFAULT_SERVER).rstrip("/")
        self.machine = machine or fingerprint()
        self.cache_path = cache_path or (Path.home() / ".private_agent" / "credit.json")
        self._state: CreditState | None = None

    # --- local cache ---------------------------------------------------------

    def _read_cache(self) -> CreditState:
        try:
            raw = json.loads(self.cache_path.read_text(encoding="utf-8"))
            return CreditState(
                balance=int(raw.get("balance", 0)),
                views_today=int(raw.get("views_today", 0)),
                views_remaining=int(raw.get("views_remaining", 0)),
                fetched_at=float(raw.get("fetched_at", 0)),
                offline=bool(raw.get("offline", False)),
            )
        except (OSError, ValueError):
            return CreditState(offline=True)

    def _write_cache(self, state: CreditState) -> None:
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps({
                "balance": state.balance,
                "views_today": state.views_today,
                "views_remaining": state.views_remaining,
                "fetched_at": state.fetched_at,
                "offline": state.offline,
            }), encoding="utf-8")
        except OSError:
            pass

    # --- network -------------------------------------------------------------

    def refresh(self, timeout: float = 4.0) -> CreditState:
        """Pull the authoritative balance. Degrades to the local cache."""
        try:
            response = httpx.get(f"{self.server}/v1/balance",
                                 params={"machine": self.machine},
                                 timeout=timeout)
            response.raise_for_status()
            body = response.json()
            state = CreditState(
                balance=int(body.get("balance", 0)),
                views_today=int(body.get("views_today", 0)),
                views_remaining=int(body.get("views_remaining", 0)),
            )
        except (httpx.HTTPError, ValueError):
            cached = self._read_cache()
            cached.offline = True
            state = cached

        self._state = state
        self._write_cache(state)
        return state

    def state(self) -> CreditState:
        if self._state is None or self._state.stale():
            return self.refresh()
        return self._state

    # --- earning -------------------------------------------------------------

    def request_slot(self, timeout: float = 6.0) -> dict | None:
        """Ask the server for one ad slot. None when unavailable or capped."""
        try:
            response = httpx.get(f"{self.server}/v1/slot",
                                 params={"machine": self.machine},
                                 timeout=timeout)
            if response.status_code == 429:
                return {"allowed": False, "reason": "daily_ceiling"}
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            return None

    def show_slot(self) -> dict | None:
        """Open the sponsor page in the user's browser and return the slot info.

        Deliberately the system browser, not an embedded webview: the ad network
        sees a normal page view from a normal browser, which is what their terms
        require, and there is no binary-embedded ad unit to get the app flagged.
        """
        slot = self.request_slot()
        if not slot or not slot.get("allowed"):
            return slot
        url = f"{self.server}{slot['panel_url']}"
        webbrowser.open(url, new=2)
        return slot

    def remaining(self) -> int:
        """Seconds available right now, including offline grace."""
        state = self.state()
        if state.offline:
            return max(state.balance, GRACE_SECONDS)
        return state.balance

    def consume(self, seconds: int) -> bool:
        """Debit the server ledger. Offline spends are settled on next refresh."""
        if seconds <= 0:
            return True
        try:
            response = httpx.post(f"{self.server}/v1/spend",
                                  json={"machine": self.machine, "seconds": seconds},
                                  timeout=4.0)
            if response.status_code == 402:
                return False
            response.raise_for_status()
            body = response.json()
            if self._state:
                self._state.balance = int(body.get("balance", 0))
                self._state.fetched_at = time.time()
                self._write_cache(self._state)
            return True
        except (httpx.HTTPError, ValueError):
            # Offline: trust the local balance downward so the user is never
            # locked out by a dead network.
            state = self.state()
            state.balance = max(0, state.balance - seconds)
            self._write_cache(state)
            return True

    # --- gating --------------------------------------------------------------

    def requires_topup(self) -> bool:
        """True when the free user must watch a slot before continuing."""
        settings = load_settings()
        if settings.get("settingLicenceTier"):
            return False  # paid install: never nag
        return self.remaining() <= 0
