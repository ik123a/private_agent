"""Subscription entitlements and metered cloud tokens.

The invariant under test: a paid customer who loses the network keeps working,
and a client can never bill more than it reserved.
"""
import base64
import hashlib
import hmac
import json
import time

import pytest
from fastapi.testclient import TestClient

from backend.core import subscription as sub

MACHINE = "machine-sub-test-0001"
SECRET = b"test-webhook-secret"


@pytest.fixture()
def api(tmp_path, monkeypatch):
    from billing import server as billing
    monkeypatch.setattr(billing, "DB_PATH", tmp_path / "billing.sqlite3")
    monkeypatch.setattr(billing, "WEBHOOK_SECRET", SECRET)
    monkeypatch.setattr(billing, "SUPERUSER_KEY", "admin-key")
    billing.init()
    return TestClient(billing.app)


# --- lease -------------------------------------------------------------------

def test_lease_roundtrip():
    entitlement = sub.Entitlement(plan="live", status="active", tokens_remaining=500)
    token = sub.sign_lease(entitlement, MACHINE)
    restored = sub.verify_lease(token, MACHINE)
    assert restored.plan == "live"
    assert restored.tokens_remaining == 500
    assert restored.active()


def test_lease_rejects_other_machine():
    token = sub.sign_lease(sub.Entitlement(plan="live"), MACHINE)
    assert sub.verify_lease(token, "someone-else") is None


def test_lease_rejects_tamper():
    token = sub.sign_lease(sub.Entitlement(plan="live"), MACHINE)
    body, _, signature = token.rpartition(".")
    forged_body = base64.urlsafe_b64encode(json.dumps({
        "plan": "agency", "status": "active", "tokens_remaining": 999999999,
        "lease_expires": int(time.time()) + 86400, "machine": MACHINE,
    }).encode()).decode().rstrip("=")
    assert sub.verify_lease(f"{forged_body}.{signature}", MACHINE) is None


def test_local_plan_is_never_active():
    assert not sub.Entitlement(plan="local").active()


def test_expired_lease_is_inactive():
    stale = sub.Entitlement(plan="live", status="active",
                            lease_expires=int(time.time()) - 10)
    assert not stale.active()
    assert not stale.can_burst()


def test_client_degrades_to_local_without_network(tmp_path):
    client = sub.SubscriptionClient(server="http://127.0.0.1:9", machine=MACHINE,
                                    cache_path=tmp_path / "ent")
    assert client.entitlement().plan == "local"


def test_client_uses_cached_lease_offline(tmp_path):
    token = sub.sign_lease(sub.Entitlement(plan="studio", status="active",
                                           tokens_remaining=1234), MACHINE)
    cache = tmp_path / "ent"
    cache.write_text(token, encoding="utf-8")
    client = sub.SubscriptionClient(server="http://127.0.0.1:9", machine=MACHINE,
                                    cache_path=cache)
    got = client.entitlement()
    assert got.plan == "studio"
    assert got.tokens_remaining == 1234


# --- server ------------------------------------------------------------------

def test_entitlement_issues_lease_for_new_machine(api):
    body = api.post("/v1/entitlement", json={"machine": MACHINE}).json()
    assert body["plan"] == "local"
    assert sub.verify_lease(body["lease"], MACHINE) is not None


def test_reserve_rejects_local_plan(api):
    assert api.post("/v1/reserve",
                    json={"machine": MACHINE, "tokens": 1000}).status_code == 402


def test_reserve_settle_cycle(api):
    api.post("/v1/admin/grant", params={"machine": MACHINE, "plan": "live",
                                        "key": "admin-key"})
    reserve = api.post("/v1/reserve", json={"machine": MACHINE, "tokens": 5000})
    assert reserve.status_code == 200
    body = reserve.json()
    assert body["tokens"] == 5000
    assert not body["partial"]

    settle = api.post("/v1/settle", json={
        "machine": MACHINE, "reservation_id": body["reservation_id"],
        "tokens_used": 3200})
    assert settle.json()["billed"] == 3200
    assert settle.json()["tokens_remaining"] == sub.PLANS["live"]["tokens"] - 3200


def test_settle_clamps_to_reservation(api):
    api.post("/v1/admin/grant", params={"machine": MACHINE, "plan": "live",
                                        "key": "admin-key"})
    reservation = api.post("/v1/reserve",
                           json={"machine": MACHINE, "tokens": 1000}).json()
    settle = api.post("/v1/settle", json={
        "machine": MACHINE, "reservation_id": reservation["reservation_id"],
        "tokens_used": 999_999})
    assert settle.json()["billed"] == 1000


def test_reserve_is_partial_when_pot_is_smaller(api):
    api.post("/v1/admin/grant", params={"machine": MACHINE, "plan": "live",
                                        "key": "admin-key"})
    # Drain the pot first.
    reservation = api.post("/v1/reserve", json={
        "machine": MACHINE, "tokens": sub.PLANS["live"]["tokens"]}).json()
    api.post("/v1/settle", json={
        "machine": MACHINE, "reservation_id": reservation["reservation_id"],
        "tokens_used": sub.PLANS["live"]["tokens"] - 50})
    small = api.post("/v1/reserve", json={"machine": MACHINE, "tokens": 5000})
    assert small.json()["tokens"] == 50
    assert small.json()["partial"] is True


def test_reservation_bound_to_machine(api):
    api.post("/v1/admin/grant", params={"machine": MACHINE, "plan": "live",
                                        "key": "admin-key"})
    reservation = api.post("/v1/reserve",
                           json={"machine": MACHINE, "tokens": 100}).json()
    stolen = api.post("/v1/settle", json={
        "machine": "other-machine-xyz", "reservation_id": reservation["reservation_id"],
        "tokens_used": 10})
    assert stolen.status_code == 403


def test_admin_requires_key(api):
    assert api.post("/v1/admin/grant",
                    params={"machine": MACHINE, "plan": "live",
                            "key": "wrong"}).status_code == 403


def test_webhook_accepts_signed_event(api):
    payload = json.dumps({
        "type": "subscription.activated",
        "data": {"metadata": {"machine": MACHINE, "plan": "studio"}},
    }).encode()
    stamp = str(int(time.time()))
    signed = f"msg-1.{stamp}.".encode() + payload
    signature = base64.b64encode(
        hmac.new(SECRET, signed, hashlib.sha256).digest()).decode()

    response = api.post("/v1/webhook/polar", content=payload, headers={
        "content-type": "application/json",
        "svix-id": "msg-1", "svix-timestamp": stamp,
        "svix-signature": f"v1,{signature}",
    })
    assert response.status_code == 200

    entitlements = api.post("/v1/entitlement", json={"machine": MACHINE}).json()
    assert entitlements["plan"] == "studio"


def test_webhook_rejects_bad_signature(api):
    payload = json.dumps({"type": "subscription.activated", "data": {}}).encode()
    response = api.post("/v1/webhook/polar", content=payload, headers={
        "content-type": "application/json",
        "svix-id": "msg-2", "svix-timestamp": str(int(time.time())),
        "svix-signature": "v1,not-a-real-signature",
    })
    assert response.status_code == 401


def test_cancel_webhook_downgrades_status(api):
    api.post("/v1/admin/grant", params={"machine": MACHINE, "plan": "live",
                                        "key": "admin-key"})
    payload = json.dumps({
        "type": "subscription.canceled",
        "data": {"metadata": {"machine": MACHINE, "plan": "live"}},
    }).encode()
    stamp = str(int(time.time()))
    signed = f"msg-3.{stamp}.".encode() + payload
    signature = base64.b64encode(
        hmac.new(SECRET, signed, hashlib.sha256).digest()).decode()

    api.post("/v1/webhook/polar", content=payload, headers={
        "content-type": "application/json",
        "svix-id": "msg-3", "svix-timestamp": stamp,
        "svix-signature": f"v1,{signature}",
    })
    entitlements = api.post("/v1/entitlement", json={"machine": MACHINE}).json()
    assert entitlements["status"] == "canceled"


def test_plans_endpoint_lists_every_tier(api):
    body = api.get("/v1/plans").json()
    assert set(body["plans"]) == set(sub.PLANS)
