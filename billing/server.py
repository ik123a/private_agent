"""Billing service: entitlements, metered cloud tokens, provider webhooks.

Three responsibilities, deliberately in one small service:

  1. Turn a subscription record into a signed entitlement lease.
  2. Hold and reconcile cloud-token reservations.
  3. Accept subscription lifecycle webhooks from Polar or Stripe.

Run
    uvicorn billing.server:app --port 8020

The ledger is authoritative here. The desktop client never decides what it is
entitled to — it only caches a lease the server signed.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.core.subscription import (
    PLANS, Entitlement, sign_lease, verify_lease,
)

WEBHOOK_SECRET = os.environ.get("PA_WEBHOOK_SECRET", "dev-webhook-secret").encode()
SUPERUSER_KEY = os.environ.get("PA_ADMIN_KEY", "")

DB_PATH = Path(os.environ.get("PA_BILLING_DB", Path(__file__).with_name("billing.sqlite3")))

RESERVATION_TTL = 300          # a reservation older than this is released
TOKENS_PER_PERIOD = {plan: spec["tokens"] for plan, spec in PLANS.items()}

app = FastAPI(title="Private Agent Billing", docs_url=None, redoc_url=None)
router = APIRouter()


# --- storage -----------------------------------------------------------------

def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    return connection


def init() -> None:
    with closing(connect()) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                machine       TEXT PRIMARY KEY,
                plan          TEXT NOT NULL DEFAULT 'local',
                status        TEXT NOT NULL DEFAULT 'active',
                period_end    INTEGER NOT NULL DEFAULT 0,
                tokens_used   INTEGER NOT NULL DEFAULT 0,
                tokens_reset  INTEGER NOT NULL DEFAULT 0,
                provider      TEXT NOT NULL DEFAULT '',
                provider_sub  TEXT NOT NULL DEFAULT '',
                updated       INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reservations (
                id         TEXT PRIMARY KEY,
                machine    TEXT NOT NULL,
                tokens     INTEGER NOT NULL,
                created    INTEGER NOT NULL,
                settled    INTEGER
            );
            CREATE INDEX IF NOT EXISTS reservations_machine ON reservations(machine, created);

            CREATE TABLE IF NOT EXISTS webhook_log (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                kind     TEXT NOT NULL,
                payload  TEXT NOT NULL,
                created  INTEGER NOT NULL
            );
            """
        )
        db.commit()


init()


# --- helpers -----------------------------------------------------------------

def period_reset(now: int) -> int:
    """First moment of the next calendar month."""
    stamp = time.gmtime(now)
    year, month = stamp.tm_year, stamp.tm_mon + 1
    if month > 12:
        year, month = year + 1, 1
    return int(time.mktime((year, month, 1, 0, 0, 0, 0, 0, 0)))


def account_for(db: sqlite3.Connection, machine: str) -> dict:
    row = db.execute("SELECT * FROM accounts WHERE machine=?", (machine,)).fetchone()
    if row is None:
        now = int(time.time())
        db.execute(
            "INSERT INTO accounts(machine, plan, status, tokens_reset, updated) "
            "VALUES (?, 'local', 'active', ?, ?)",
            (machine, period_reset(now), now))
        db.commit()
        row = db.execute("SELECT * FROM accounts WHERE machine=?", (machine,)).fetchone()

    account = dict(row)
    now = int(time.time())

    # Roll the monthly pot forward on first use after the boundary.
    if now >= account["tokens_reset"]:
        db.execute(
            "UPDATE accounts SET tokens_used=0, tokens_reset=?, updated=? WHERE machine=?",
            (period_reset(now), now, machine))
        db.commit()
        account["tokens_used"] = 0
        account["tokens_reset"] = period_reset(now)

    return account


def allowance(account: dict) -> int:
    return TOKENS_PER_PERIOD.get(account["plan"], 0)


def remaining(account: dict, db: sqlite3.Connection) -> int:
    held = db.execute(
        "SELECT COALESCE(SUM(tokens),0) AS held FROM reservations "
        "WHERE machine=? AND settled IS NULL AND created > ?",
        (account["machine"], int(time.time()) - RESERVATION_TTL)).fetchone()["held"]
    return max(0, allowance(account) - account["tokens_used"] - held)


def release_stale(db: sqlite3.Connection) -> None:
    db.execute(
        "DELETE FROM reservations WHERE settled IS NULL AND created <= ?",
        (int(time.time()) - RESERVATION_TTL,))
    db.commit()


def entitlement_for(account: dict, db: sqlite3.Connection) -> Entitlement:
    return Entitlement(
        plan=account["plan"],
        status=account["status"],
        period_end=account["period_end"],
        tokens_remaining=remaining(account, db),
        tokens_reset_at=account["tokens_reset"],
        features=list(PLANS.get(account["plan"], {}).keys()),
    )


# --- webhook verification ----------------------------------------------------

def verify_webhook(body: bytes, headers: dict[str, str]) -> bool:
    """Accept Svix-style (Polar) or Stripe-style signatures."""
    svix_id = headers.get("svix-id") or headers.get("webhook-id")
    svix_time = headers.get("svix-timestamp") or headers.get("webhook-timestamp")
    svix_signature = headers.get("svix-signature") or headers.get("webhook-signature")

    if svix_id and svix_time and svix_signature:
        try:
            if abs(time.time() - int(svix_time)) > 300:
                return False
        except ValueError:
            return False
        signed = f"{svix_id}.{svix_time}.{body.decode('utf-8', 'replace')}"
        expected = hmac.new(WEBHOOK_SECRET, signed.encode(), hashlib.sha256).digest()
        import base64
        expected_b64 = base64.b64encode(expected).decode()
        for candidate in svix_signature.split(" "):
            candidate = candidate.split(",", 1)[-1]
            if hmac.compare_digest(candidate, expected_b64):
                return True
        return False

    stripe_signature = headers.get("stripe-signature")
    if stripe_signature:
        parts = dict(item.split("=", 1) for item in stripe_signature.split(",")
                     if "=" in item)
        timestamp, signature = parts.get("t"), parts.get("v1")
        if not timestamp or not signature:
            return False
        try:
            if abs(time.time() - int(timestamp)) > 300:
                return False
        except ValueError:
            return False
        expected = hmac.new(WEBHOOK_SECRET, f"{timestamp}.".encode() + body,
                            hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    # No signature at all: only acceptable in local development.
    return bool(os.environ.get("PA_ALLOW_UNSIGNED_WEBHOOKS"))


# --- models ------------------------------------------------------------------

class EntitlementRequest(BaseModel):
    machine: str = Field(min_length=8, max_length=64)
    licence_key: str = ""


class ReserveRequest(BaseModel):
    machine: str = Field(min_length=8, max_length=64)
    tokens: int = Field(gt=0, le=2_000_000)


class SettleRequest(BaseModel):
    machine: str = Field(min_length=8, max_length=64)
    reservation_id: str = Field(min_length=8, max_length=64)
    tokens_used: int = Field(ge=0, le=2_000_000)


# --- routes ------------------------------------------------------------------

@router.get("/v1/health")
def health() -> dict:
    return {"ok": True, "plans": sorted(PLANS)}


@router.get("/v1/plans")
def plans() -> dict:
    return {"plans": {name: spec for name, spec in PLANS.items()}}


@router.post("/v1/entitlement")
def entitlement(request: EntitlementRequest) -> JSONResponse:
    with closing(connect()) as db:
        release_stale(db)
        account = account_for(db, request.machine)
        lease = sign_lease(entitlement_for(account, db), request.machine)
        body = entitlement_for(account, db)
    return JSONResponse({
        "lease": lease,
        "plan": body.plan,
        "status": body.status,
        "tokens_remaining": body.tokens_remaining,
        "tokens_reset_at": body.tokens_reset_at,
    })


@router.post("/v1/reserve")
def reserve(request: ReserveRequest) -> JSONResponse:
    with closing(connect()) as db:
        release_stale(db)
        account = account_for(db, request.machine)
        available = remaining(account, db)

        if available <= 0:
            raise HTTPException(402, "no tokens remaining this period")
        grant = min(request.tokens, available)

        reservation_id = secrets.token_hex(12)
        db.execute(
            "INSERT INTO reservations(id, machine, tokens, created) VALUES (?,?,?,?)",
            (reservation_id, request.machine, grant, int(time.time())))
        db.commit()

    return JSONResponse({
        "reservation_id": reservation_id,
        "tokens": grant,
        "partial": grant < request.tokens,
    })


@router.post("/v1/settle")
def settle(request: SettleRequest) -> dict:
    with closing(connect()) as db:
        row = db.execute(
            "SELECT machine, tokens, settled FROM reservations WHERE id=?",
            (request.reservation_id,)).fetchone()

        if row is None:
            raise HTTPException(404, "unknown reservation")
        if row["machine"] != request.machine:
            raise HTTPException(403, "reservation belongs to another machine")
        if row["settled"] is not None:
            return {"ok": True, "already_settled": True}

        # Never bill more than was held. A misbehaving client cannot overspend.
        billed = min(request.tokens_used, row["tokens"])
        db.execute("UPDATE reservations SET settled=? WHERE id=?",
                   (int(time.time()), request.reservation_id))
        db.execute("UPDATE accounts SET tokens_used = tokens_used + ?, updated=? "
                   "WHERE machine=?", (billed, int(time.time()), request.machine))
        db.commit()
        account = account_for(db, request.machine)
        left = remaining(account, db)

    return {"ok": True, "billed": billed, "tokens_remaining": left}


@router.post("/v1/webhook/{provider}")
async def webhook(provider: str, request: Request) -> dict:
    body = await request.body()
    headers = {k.lower(): v for k, v in request.headers.items()}

    if not verify_webhook(body, headers):
        raise HTTPException(401, "invalid signature")

    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(400, "invalid json") from None

    kind = str(payload.get("type", ""))
    data = payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}

    # Both Polar and Stripe put the customer reference in metadata.
    metadata = data.get("metadata") or {}
    machine = str(metadata.get("machine") or payload.get("machine") or "")
    plan = str(metadata.get("plan") or "").lower()

    now = int(time.time())
    with closing(connect()) as db:
        db.execute(
            "INSERT INTO webhook_log(provider, kind, payload, created) VALUES (?,?,?,?)",
            (provider, kind, json.dumps(payload)[:20000], now))

        if machine and plan in PLANS:
            if any(word in kind for word in ("activated", "created", "active",
                                             "renewed", "payment_succeeded")):
                db.execute(
                    "INSERT INTO accounts(machine, plan, status, tokens_reset, "
                    "provider, updated) VALUES (?,?,'active',?,?,?) "
                    "ON CONFLICT(machine) DO UPDATE SET "
                    "plan=excluded.plan, status='active', provider=excluded.provider, "
                    "updated=excluded.updated",
                    (machine, plan, period_reset(now), provider, now))
            elif any(word in kind for word in ("canceled", "cancelled", "revoked")):
                db.execute(
                    "UPDATE accounts SET status='canceled', updated=? WHERE machine=?",
                    (now, machine))
            elif any(word in kind for word in ("past_due", "failed", "unpaid")):
                db.execute(
                    "UPDATE accounts SET status='past_due', updated=? WHERE machine=?",
                    (now, machine))

        db.commit()

    return {"ok": True, "event": kind}


# --- admin (guarded by an env key, absent by default) ------------------------

@router.post("/v1/admin/grant")
def admin_grant(machine: str, plan: str, key: str = "") -> dict:
    if not SUPERUSER_KEY or not hmac.compare_digest(key, SUPERUSER_KEY):
        raise HTTPException(403, "admin key required")
    if plan not in PLANS:
        raise HTTPException(400, "unknown plan")
    now = int(time.time())
    with closing(connect()) as db:
        db.execute(
            "INSERT INTO accounts(machine, plan, status, tokens_reset, updated) "
            "VALUES (?,?,'active',?,?) "
            "ON CONFLICT(machine) DO UPDATE SET plan=excluded.plan, status='active'",
            (machine, plan, period_reset(now), now))
        db.commit()
    return {"ok": True, "machine": machine, "plan": plan}


app.include_router(router)
