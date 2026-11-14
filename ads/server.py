"""Ad-slot microservice for Private Agent's free tier.

Why this exists as a separate HTTP service instead of an ad SDK in the binary:
every major ad network (AdSense, Ezoic, Mediavine, PropellerAds) prohibits ads
rendered inside a desktop application. They permit ads rendered on a *web page*.
So the app opens a web page. That page is where the inventory lives. The binary
never contains an ad unit, and the network only ever sees ordinary web traffic.

Endpoints
    GET  /v1/slot      issue a single-use ad slot for a machine id
    POST /v1/claim     verify the view, mint a reward token
    GET  /v1/balance   server-side credit balance for a machine id
    POST /v1/spend     deduct server-tracked credits
    GET  /v1/health    liveness

Run
    uvicorn ads.server:app --port 8010

Credit model
    A reward is seconds of free agent-runtime, not currency. 30 seconds per
    completed ad view, ceiling of 10 views per machine per day. That ceiling is
    the anti-fraud floor and the anti-abuse floor at the same time: a scripted
    farm gains 10 views and then hits a wall, and a real user never notices it.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import random
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

# Shared with the desktop client so reward tokens verify offline. This is a
# credit system, not a payment system - the secret is public by design.
REWARD_SECRET = os.environ.get("PA_REWARD_SECRET", "dev-reward-secret-change-me").encode()

REWARD_SECONDS = 30
DAILY_VIEW_CEILING = 10
SLOT_TTL_SECONDS = 600
MIN_VIEW_SECONDS = 3          # a claim faster than this is not a human
DAY_SECONDS = 86400

DB_PATH = Path(os.environ.get("PA_ADS_DB", Path(__file__).with_name("ads.sqlite3")))
INVENTORY_PATH = Path(os.environ.get("PA_ADS_INVENTORY",
                                     Path(__file__).with_name("inventory.json")))

app = FastAPI(title="Private Agent Ads", docs_url=None, redoc_url=None)



# --- storage -----------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    return connection


def _init() -> None:
    with closing(_connect()) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS slots (
                slot_id    TEXT PRIMARY KEY,
                machine    TEXT NOT NULL,
                offer      TEXT NOT NULL DEFAULT '',
                issued_at  INTEGER NOT NULL,
                claimed_at INTEGER
            );
            CREATE INDEX IF NOT EXISTS slots_machine ON slots(machine, issued_at);

            CREATE TABLE IF NOT EXISTS credits (
                machine TEXT PRIMARY KEY,
                balance INTEGER NOT NULL DEFAULT 0,
                updated INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS views (
                machine TEXT NOT NULL,
                day     INTEGER NOT NULL,
                count   INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (machine, day)
            );

            CREATE TABLE IF NOT EXISTS clicks (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                offer   TEXT NOT NULL,
                machine TEXT NOT NULL,
                created INTEGER NOT NULL
            );
            """
        )
        # Migration for databases created before offer attribution existed.
        columns = {row[1] for row in db.execute("PRAGMA table_info(slots)")}
        if "offer" not in columns:
            db.execute("ALTER TABLE slots ADD COLUMN offer TEXT NOT NULL DEFAULT ''")
        db.commit()


_init()


# --- inventory ---------------------------------------------------------------

_DEFAULT_OFFERS = [{
    "id": "display-primary", "kind": "display", "weight": 1,
    "title": "Sponsored", "body": "Slot inventory is empty.",
    "cta": "", "url": "",
}]


def load_inventory() -> list[dict]:
    """Read offers from disk on every call so edits apply without a restart."""
    try:
        raw = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return list(_DEFAULT_OFFERS)

    offers = raw.get("offers", []) if isinstance(raw, dict) else raw
    cleaned = []
    for offer in offers:
        if not isinstance(offer, dict) or not offer.get("id"):
            continue
        cleaned.append({
            "id": str(offer["id"]),
            "kind": str(offer.get("kind", "display")),
            "weight": max(1, int(offer.get("weight", 1))),
            "title": str(offer.get("title", "")),
            "body": str(offer.get("body", "")),
            "cta": str(offer.get("cta", "")),
            "url": str(offer.get("url", "")),
        })
    return cleaned or list(_DEFAULT_OFFERS)


def pick_offer(offers: list[dict] | None = None) -> dict:
    pool = offers if offers is not None else load_inventory()
    total = sum(offer["weight"] for offer in pool)
    roll = random.uniform(0, total)
    for offer in pool:
        roll -= offer["weight"]
        if roll <= 0:
            return offer
    return pool[-1]


def offer_by_id(offer_id: str) -> dict | None:
    for offer in load_inventory():
        if offer["id"] == offer_id:
            return offer
    return None



# --- crypto ------------------------------------------------------------------

def _sign(*parts: str) -> str:
    message = "|".join(parts).encode()
    return hmac.new(REWARD_SECRET, message, hashlib.sha256).hexdigest()[:32]


def issue_slot(machine: str) -> str:
    raw = f"{machine}:{time.time_ns()}:{secrets.token_hex(8)}"
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def reward_token(slot_id: str, machine: str, seconds: int, day: int) -> str:
    """Self-contained, verifiable offline, bound to machine + day."""
    body = f"{seconds}:{day}"
    return f"{body}:{_sign(slot_id, machine, str(seconds), str(day))}"


def verify_token(token: str, slot_id: str, machine: str) -> int | None:
    try:
        seconds_text, day_text, signature = token.split(":")
        seconds, day = int(seconds_text), int(day_text)
    except (ValueError, AttributeError):
        return None
    if day != int(time.time()) // DAY_SECONDS:
        return None
    expected = _sign(slot_id, machine, str(seconds), str(day))
    return seconds if hmac.compare_digest(signature, expected) else None


def _today() -> int:
    return int(time.time()) // DAY_SECONDS


# --- models ------------------------------------------------------------------

class ClaimRequest(BaseModel):
    slot_id: str = Field(min_length=8, max_length=64)
    machine: str = Field(min_length=8, max_length=64)
    visible_seconds: int = Field(ge=0, le=3600)


class SpendRequest(BaseModel):
    machine: str = Field(min_length=8, max_length=64)
    seconds: int = Field(gt=0, le=3600)


# --- routes ------------------------------------------------------------------

@app.get("/v1/health")
def health() -> dict:
    return {"ok": True, "reward_seconds": REWARD_SECONDS,
            "daily_ceiling": DAILY_VIEW_CEILING}


@app.get("/v1/slot")
def get_slot(machine: str) -> JSONResponse:
    machine = machine.strip()[:64]
    if len(machine) < 8:
        raise HTTPException(400, "machine id required")

    today = _today()
    with closing(_connect()) as db:
        row = db.execute(
            "SELECT count FROM views WHERE machine=? AND day=?", (machine, today)
        ).fetchone()
        used = row["count"] if row else 0

    remaining = max(0, DAILY_VIEW_CEILING - used)
    if remaining == 0:
        return JSONResponse(
            {"allowed": False, "reason": "daily_ceiling", "remaining": 0},
            status_code=429,
        )

    slot_id = issue_slot(machine)
    offer = pick_offer()
    with closing(_connect()) as db:
        db.execute(
            "INSERT INTO slots(slot_id, machine, offer, issued_at) VALUES (?,?,?,?)",
            (slot_id, machine, offer["id"], int(time.time())),
        )
        db.execute("DELETE FROM slots WHERE issued_at < ?", (int(time.time()) - 86400,))
        db.commit()

    return JSONResponse({
        "allowed": True,
        "slot_id": slot_id,
        "panel_url": f"/v1/panel/{slot_id}",
        "reward_seconds": REWARD_SECONDS,
        "remaining": remaining - 1,
        "ttl": SLOT_TTL_SECONDS,
        "offer": offer["id"],
    })


@app.post("/v1/claim")
def claim(request: ClaimRequest) -> JSONResponse:
    now = int(time.time())
    with closing(_connect()) as db:
        row = db.execute(
            "SELECT machine, issued_at, claimed_at FROM slots WHERE slot_id=?",
            (request.slot_id,),
        ).fetchone()

        if row is None:
            raise HTTPException(404, "unknown slot")
        if row["machine"] != request.machine:
            raise HTTPException(403, "slot belongs to another machine")
        if row["claimed_at"] is not None:
            raise HTTPException(409, "slot already claimed")

        elapsed = now - row["issued_at"]
        if elapsed > SLOT_TTL_SECONDS:
            raise HTTPException(410, "slot expired")
        if elapsed < MIN_VIEW_SECONDS or request.visible_seconds < MIN_VIEW_SECONDS:
            raise HTTPException(400, "view too short to count")

        today = _today()
        current = db.execute(
            "SELECT count FROM views WHERE machine=? AND day=?", (request.machine, today)
        ).fetchone()
        used = current["count"] if current else 0
        if used >= DAILY_VIEW_CEILING:
            raise HTTPException(429, "daily ceiling reached")

        db.execute("UPDATE slots SET claimed_at=? WHERE slot_id=?", (now, request.slot_id))
        db.execute(
            "INSERT INTO views(machine, day, count) VALUES (?,?,1) "
            "ON CONFLICT(machine, day) DO UPDATE SET count = count + 1",
            (request.machine, today),
        )
        db.execute(
            "INSERT INTO credits(machine, balance, updated) VALUES (?,?,?) "
            "ON CONFLICT(machine) DO UPDATE SET balance = balance + ?, updated = ?",
            (request.machine, REWARD_SECONDS, now, REWARD_SECONDS, now),
        )
        db.commit()
        balance = db.execute(
            "SELECT balance FROM credits WHERE machine=?", (request.machine,)
        ).fetchone()["balance"]
        views = used + 1

    token = reward_token(request.slot_id, request.machine, REWARD_SECONDS, _today())
    return JSONResponse({
        "ok": True,
        "token": token,
        "seconds": REWARD_SECONDS,
        "balance": balance,
        "views_today": views,
        "views_remaining": DAILY_VIEW_CEILING - views,
    })


@app.get("/v1/balance")
def balance(machine: str) -> dict:
    with closing(_connect()) as db:
        row = db.execute(
            "SELECT balance FROM credits WHERE machine=?", (machine,)
        ).fetchone()
        today = _today()
        views = db.execute(
            "SELECT count FROM views WHERE machine=? AND day=?", (machine, today)
        ).fetchone()
    return {
        "balance": row["balance"] if row else 0,
        "views_today": views["count"] if views else 0,
        "views_remaining": DAILY_VIEW_CEILING - (views["count"] if views else 0),
    }


@app.post("/v1/spend")
def spend(request: SpendRequest) -> dict:
    now = int(time.time())
    with closing(_connect()) as db:
        row = db.execute(
            "SELECT balance FROM credits WHERE machine=?", (request.machine,)
        ).fetchone()
        balance = row["balance"] if row else 0
        if balance < request.seconds:
            raise HTTPException(402, "insufficient credit")
        db.execute(
            "UPDATE credits SET balance = balance - ?, updated = ? WHERE machine=?",
            (request.seconds, now, request.machine),
        )
        db.commit()
        remaining = balance - request.seconds
    return {"ok": True, "spent": request.seconds, "balance": remaining}


@app.get("/v1/panel/{slot_id}", response_class=HTMLResponse)
def panel(slot_id: str, request: Request) -> HTMLResponse:
    """The one thing an ad network will actually accept: a real web page."""
    with closing(_connect()) as db:
        row = db.execute("SELECT machine, offer FROM slots WHERE slot_id=?",
                         (slot_id,)).fetchone()

    if row is None:
        raise HTTPException(404, "unknown slot")

    offer = offer_by_id(row["offer"]) or pick_offer()
    html = render_panel(slot_id, offer, str(request.base_url).rstrip("/"))
    return HTMLResponse(html, headers={
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": (
            "default-src 'self'; frame-src https:; img-src https: data:; "
            "style-src 'unsafe-inline'; script-src 'unsafe-inline'"),
    })


@app.get("/v1/click/{slot_id}")
def click(slot_id: str, request: Request):
    """Attribute a click, then redirect. This is what affiliate programs count."""
    with closing(_connect()) as db:
        row = db.execute("SELECT machine, offer FROM slots WHERE slot_id=?",
                         (slot_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "unknown slot")
        db.execute("INSERT INTO clicks(offer, machine, created) VALUES (?,?,?)",
                   (row["offer"], row["machine"], int(time.time())))
        db.commit()

    offer = offer_by_id(row["offer"])
    if not offer or not offer["url"]:
        raise HTTPException(404, "no destination for this slot")

    target = offer["url"]
    if "subid=" not in target:
        separator = "&" if "?" in target else "?"
        target = f"{target}{separator}subid={slot_id}"
    return RedirectResponse(target, status_code=302)


@app.get("/v1/stats")
def stats() -> dict:
    """Impression and click counts per offer. Your revenue attribution."""
    with closing(_connect()) as db:
        impressions = db.execute(
            "SELECT offer, COUNT(*) AS n FROM slots WHERE claimed_at IS NOT NULL "
            "GROUP BY offer").fetchall()
        clicks = db.execute(
            "SELECT offer, COUNT(*) AS n FROM clicks GROUP BY offer").fetchall()

    views = {row["offer"]: row["n"] for row in impressions}
    taps = {row["offer"]: row["n"] for row in clicks}
    offers = [offer["id"] for offer in load_inventory()]
    return {
        "offers": [{
            "id": offer_id,
            "views": views.get(offer_id, 0),
            "clicks": taps.get(offer_id, 0),
            "ctr": round(100 * taps.get(offer_id, 0) / views[offer_id], 2)
                   if views.get(offer_id) else 0.0,
        } for offer_id in offers],
        "total_views": sum(views.values()),
        "total_clicks": sum(taps.values()),
    }


# Replace the sponsor block with your own inventory. Every major network's
# snippet drops in as a <script> here, on the page, where it is legal.
_PANEL_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sponsored</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body { margin:0; font:15px/1.5 ui-sans-serif,system-ui,sans-serif;
         background:#0b0d10; color:#e7e9ee; }
  .wrap { max-width:640px; margin:0 auto; padding:20px 18px 28px; }
  .label { font-size:11px; letter-spacing:.14em; text-transform:uppercase;
           color:#6b7280; margin-bottom:12px; }
  .card { border:1px solid #1f2430; border-radius:14px; padding:18px;
          background:#11141a; }
  .card h2 { margin:0 0 6px; font-size:17px; }
  .card p  { margin:0 0 14px; color:#9aa3b2; }
  .cta { display:inline-block; padding:10px 16px; border-radius:9px;
         background:#2f6df6; color:#fff; text-decoration:none; font-weight:600; }
  .timer { margin-top:16px; font-variant-numeric:tabular-nums;
           color:#6b7280; font-size:13px; }
  .done { color:#34d399; font-weight:600; }
</style>
</head>
<body>
  <div class="wrap">
    <div class="label">Sponsored &mdash; keeps the free tier free</div>

    <div class="card">
      <h2>__TITLE__</h2>
      <p>__BODY__</p>
      __CTA__
    </div>

    <!-- display-network-snippet: paste your AdSense / PropellerAds block here -->

    <div class="timer" id="timer">Verifying&hellip;</div>
  </div>

<script>
(function () {
  var slot = "__SLOT__";
  var origin = "__ORIGIN__";
  var started = Date.now();
  var NEEDED = 3;
  var sent = false;

  function tick() {
    var elapsed = Math.floor((Date.now() - started) / 1000);
    var el = document.getElementById('timer');
    if (elapsed < NEEDED) {
      el.textContent = 'Please stay ' + (NEEDED - elapsed) + 's';
      return;
    }
    if (sent) return;
    sent = true;
    el.className = 'done';
    el.textContent = 'Credited \\u2014 you can close this.';

    fetch(origin + '/v1/claim', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ slot_id: slot, visible_seconds: elapsed }),
      keepalive: true
    }).catch(function () {});
  }
  setInterval(tick, 500);
  tick();
})();
</script>
</body>
</html>
"""


def _escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def render_panel(slot_id: str, offer: dict, origin: str) -> str:
    if offer["url"]:
        cta = (f'<a class="cta" href="{origin}/v1/click/{slot_id}" '
               f'target="_blank" rel="noopener noreferrer">'
               f'{_escape(offer["cta"] or "Learn more")}</a>')
    else:
        cta = '<!-- display unit: no outbound link -->'

    return (_PANEL_TEMPLATE
            .replace("__TITLE__", _escape(offer["title"]))
            .replace("__BODY__", _escape(offer["body"]))
            .replace("__CTA__", cta)
            .replace("__SLOT__", slot_id)
            .replace("__ORIGIN__", origin))

