"""Ad-funded free tier: slot issue -> claim -> credit -> spend.

Run against an in-process TestClient so the suite needs no network and no port
binding. The money path has to be boring and deterministic.
"""
import json
import time

import pytest
import httpx
from fastapi.testclient import TestClient

from ads import server as ads_server
from backend.core import ads as client_module


@pytest.fixture()
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(ads_server, "DB_PATH", tmp_path / "ads.sqlite3")
    ads_server._init()
    return TestClient(ads_server.app)


MACHINE = "machine-abcdef123456"


def _full_cycle(api, machine=MACHINE):
    slot = api.get("/v1/slot", params={"machine": machine})
    assert slot.status_code == 200
    slot_id = slot.json()["slot_id"]
    # Age the slot past the human-view floor.
    with ads_server._connect() as db:
        db.execute("UPDATE slots SET issued_at=? WHERE slot_id=?",
                   (int(time.time()) - 5, slot_id))
        db.commit()
    claim = api.post("/v1/claim", json={
        "slot_id": slot_id, "machine": machine, "visible_seconds": 5})
    return slot_id, claim


def test_health_reports_terms(api):
    body = api.get("/v1/health").json()
    assert body["ok"] is True
    assert body["reward_seconds"] > 0
    assert body["daily_ceiling"] > 0


def test_slot_issue_and_claim_credits(api):
    _, claim = _full_cycle(api)
    assert claim.status_code == 200
    body = claim.json()
    assert body["ok"] is True
    assert body["seconds"] == ads_server.REWARD_SECONDS
    assert body["balance"] == ads_server.REWARD_SECONDS
    assert body["views_today"] == 1


def test_slot_cannot_be_claimed_twice(api):
    slot_id, first = _full_cycle(api)
    assert first.status_code == 200
    again = api.post("/v1/claim", json={
        "slot_id": slot_id, "machine": MACHINE, "visible_seconds": 5})
    assert again.status_code == 409


def test_slot_bound_to_machine(api):
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    with ads_server._connect() as db:
        db.execute("UPDATE slots SET issued_at=? WHERE slot_id=?",
                   (int(time.time()) - 5, slot["slot_id"]))
        db.commit()
    stolen = api.post("/v1/claim", json={
        "slot_id": slot["slot_id"], "machine": "other-machine-99999",
        "visible_seconds": 5})
    assert stolen.status_code == 403


def test_instant_claim_rejected(api):
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    quick = api.post("/v1/claim", json={
        "slot_id": slot["slot_id"], "machine": MACHINE, "visible_seconds": 0})
    assert quick.status_code == 400


def test_expired_slot_rejected(api):
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    with ads_server._connect() as db:
        db.execute("UPDATE slots SET issued_at=? WHERE slot_id=?",
                   (int(time.time()) - ads_server.SLOT_TTL_SECONDS - 10,
                    slot["slot_id"]))
        db.commit()
    expired = api.post("/v1/claim", json={
        "slot_id": slot["slot_id"], "machine": MACHINE, "visible_seconds": 5})
    assert expired.status_code == 410


def test_daily_ceiling_enforced(api):
    other = "machine-ceiling-test"
    for _ in range(ads_server.DAILY_VIEW_CEILING):
        _, claim = _full_cycle(api, other)
        assert claim.status_code == 200
    blocked = api.get("/v1/slot", params={"machine": other})
    assert blocked.status_code == 429


def test_spend_debits_and_refuses_overdraft(api):
    _full_cycle(api)
    spend = api.post("/v1/spend", json={"machine": MACHINE, "seconds": 10})
    assert spend.json()["balance"] == ads_server.REWARD_SECONDS - 10
    overdraft = api.post("/v1/spend", json={"machine": MACHINE, "seconds": 3600})
    assert overdraft.status_code == 402


def test_spend_rejects_absurd_amount_at_the_schema(api):
    absurd = api.post("/v1/spend", json={"machine": MACHINE, "seconds": 999999})
    assert absurd.status_code == 422


def test_reward_token_verifies_and_is_day_bound(api):
    slot_id, claim = _full_cycle(api)
    token = claim.json()["token"]
    assert ads_server.verify_token(token, slot_id, MACHINE) == ads_server.REWARD_SECONDS
    assert ads_server.verify_token(token, slot_id, "someone-else") is None
    assert ads_server.verify_token("garbage", slot_id, MACHINE) is None


def test_panel_page_serves_without_store(api):
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    page = api.get(f"/v1/panel/{slot['slot_id']}")
    assert page.status_code == 200
    assert "Sponsored" in page.text
    assert page.headers["cache-control"] == "no-store"


@pytest.fixture()
def direct_loopback_http(monkeypatch):
    get, post = httpx.get, httpx.post
    monkeypatch.setattr(httpx, "get", lambda *a, **kw: get(*a, trust_env=False, **kw))
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: post(*a, trust_env=False, **kw))


def test_client_degrades_to_grace_when_server_is_down(tmp_path, direct_loopback_http):
    dead = "http://127.0.0.1:9"  # discard port: connection refused immediately
    client = client_module.AdClient(server=dead, machine=MACHINE,
                                    cache_path=tmp_path / "credit.json")
    assert client.remaining() >= client_module.GRACE_SECONDS


def test_client_consume_offline_never_locks_out(tmp_path, direct_loopback_http):
    dead = "http://127.0.0.1:9"
    client = client_module.AdClient(server=dead, machine=MACHINE,
                                    cache_path=tmp_path / "credit.json")
    assert client.consume(10) is True


# --- inventory, click attribution, stats ------------------------------------

def _inventory(tmp_path, monkeypatch, offers):
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps({"offers": offers}), encoding="utf-8")
    monkeypatch.setattr(ads_server, "INVENTORY_PATH", path)
    return path


def test_inventory_loads_and_normalises(tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "a", "kind": "affiliate", "weight": 3, "title": "A",
         "body": "", "cta": "Go", "url": "https://example.com/a"},
        {"id": "b"},
    ])
    offers = ads_server.load_inventory()
    assert [offer["id"] for offer in offers] == ["a", "b"]
    assert offers[1]["kind"] == "display"
    assert offers[1]["weight"] >= 1


def test_inventory_falls_back_when_file_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(ads_server, "INVENTORY_PATH", tmp_path / "nope.json")
    offers = ads_server.load_inventory()
    assert len(offers) >= 1
    assert offers[0]["id"] == "display-primary"


def test_inventory_ignores_junk_offers(tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "", "title": "nameless"},
        "not-a-dict",
        {"id": "good", "title": "ok"},
    ])
    assert [offer["id"] for offer in ads_server.load_inventory()] == ["good"]


def test_pick_offer_respects_weight(tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "heavy", "weight": 100},
        {"id": "light", "weight": 1},
    ])
    picks = [ads_server.pick_offer()["id"] for _ in range(600)]
    assert picks.count("heavy") > picks.count("light") * 10


def test_slot_records_the_offer_served(api, tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [{"id": "only", "title": "Only"}])
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    assert slot["offer"] == "only"
    page = api.get(f"/v1/panel/{slot['slot_id']}")
    assert "Only" in page.text


def test_panel_escapes_offer_text(api, tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "xss", "title": "<script>alert(1)</script>", "body": "a & b"}])
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    page = api.get(f"/v1/panel/{slot['slot_id']}")
    assert "<script>alert(1)</script>" not in page.text
    assert "&lt;script&gt;" in page.text
    assert "a &amp; b" in page.text


def test_display_offer_has_no_outbound_link(api, tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "plain", "kind": "display", "title": "Plain", "url": ""}])
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    page = api.get(f"/v1/panel/{slot['slot_id']}")
    assert "/v1/click/" not in page.text


def test_click_redirects_and_carries_subid(api, tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "aff", "title": "Aff", "url": "https://example.com/offer"}])
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    response = api.get(f"/v1/click/{slot['slot_id']}", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"].startswith("https://example.com/offer?subid=")


def test_click_preserves_existing_query(api, tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "aff", "title": "Aff", "url": "https://example.com/o?ref=1"}])
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    response = api.get(f"/v1/click/{slot['slot_id']}", follow_redirects=False)
    assert "ref=1&subid=" in response.headers["location"]


def test_click_on_display_offer_is_404(api, tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "plain", "title": "Plain", "url": ""}])
    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    assert api.get(f"/v1/click/{slot['slot_id']}",
                   follow_redirects=False).status_code == 404


def test_click_on_unknown_slot_is_404(api):
    assert api.get("/v1/click/doesnotexist",
                   follow_redirects=False).status_code == 404


def test_stats_reports_ctr(api, tmp_path, monkeypatch):
    _inventory(tmp_path, monkeypatch, [
        {"id": "aff", "title": "Aff", "url": "https://example.com/o"}])

    for _ in range(2):
        slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
        with ads_server._connect() as db:
            db.execute("UPDATE slots SET issued_at=? WHERE slot_id=?",
                       (int(time.time()) - 5, slot["slot_id"]))
            db.commit()
        api.post("/v1/claim", json={"slot_id": slot["slot_id"],
                                    "machine": MACHINE, "visible_seconds": 5})

    slot = api.get("/v1/slot", params={"machine": MACHINE}).json()
    api.get(f"/v1/click/{slot['slot_id']}", follow_redirects=False)

    body = api.get("/v1/stats").json()
    entry = next(o for o in body["offers"] if o["id"] == "aff")
    assert entry["views"] == 2
    assert entry["clicks"] == 1
    assert entry["ctr"] == 50.0
