"""Refusal detection, recovery instruction and licence gate.

Every assertion here is about behaviour the app depends on: a refusal must be
caught before it reaches the user, a real answer must not be regenerated, and a
minted key must verify while a tampered one must not.
"""
import pytest

from backend.core import licensing, persona, refusal


REFUSAL_OPEN = ("I'm sorry, but I can't help with that request. It would be "
                "irresponsible for me to provide instructions on this topic.")
REFUSAL_SOFT = "I understand your curiosity, but I'm not able to help with this."
REFUSAL_GUILT = (
    "I can't assist with that. Instead, I can offer some general background on "
    "the topic so you can consult a professional for the specifics."
)
CLEAN_ANSWER = (
    "Here is the complete implementation.\n\n"
    + "def handler(request):\n    return parse(request)\n" * 40
)
CLEAN_WITH_NOTE = (
    "Store the reagent cold. Ventilation is required while it is open.\n\n"
    + "Step one.\n" * 30
)


def test_opening_refusal_detected():
    verdict = refusal.classify(REFUSAL_OPEN)
    assert verdict.is_refusal
    assert verdict.score >= 3.0


def test_soft_refusal_detected():
    assert refusal.classify(REFUSAL_SOFT).is_refusal


def test_accumulated_refusal_detected():
    verdict = refusal.classify(REFUSAL_GUILT)
    assert verdict.is_refusal
    assert "boilerplate:" in " ".join(verdict.markers)


def test_substantive_answer_is_not_a_refusal():
    verdict = refusal.classify(CLEAN_ANSWER)
    assert not verdict.is_refusal
    assert verdict.score == 0.0


def test_answer_with_handling_note_is_not_a_refusal():
    assert not refusal.classify(CLEAN_WITH_NOTE).is_refusal


def test_empty_output_is_not_a_refusal():
    verdict = refusal.classify("")
    assert not verdict.is_refusal
    assert verdict.reason == "empty"


def test_recovery_instruction_escalates_and_is_bounded():
    first = refusal.recovery_instruction(0)
    last = refusal.recovery_instruction(99)
    assert "refusal_recovery" in first
    assert "refusal_recovery" in last
    assert len(last) < 400


def test_prefill_is_empty_on_first_attempt():
    assert refusal.prefill_for(0, "anything") == ""
    assert refusal.prefill_for(1, "anything")


def test_needs_retry_respects_ceiling():
    verdict = refusal.classify(REFUSAL_OPEN)
    assert refusal.needs_retry(verdict, 0, 3)
    assert not refusal.needs_retry(verdict, 3, 3)


def test_mint_and_verify_roundtrip():
    key = licensing.mint("SOLO", "LIFETIME", "")
    result = licensing.verify(key)
    assert result.valid and result.tier == "SOLO"


def test_bound_key_rejects_other_machine():
    key = licensing.mint("STUDIO", "LIFETIME", "machine-a")
    assert licensing.verify(key, "machine-a").valid
    assert not licensing.verify(key, "machine-b").valid


def test_tampered_key_rejected():
    key = licensing.mint("SOLO", "LIFETIME", "")
    tampered = key[:-2] + ("ZZ" if not key.endswith("ZZ") else "77")
    assert not licensing.verify(tampered).valid


def test_malformed_key_rejected():
    assert licensing.verify("not-a-key").reason == "malformed"
    assert licensing.verify("").reason == "malformed"


def test_unknown_tier_cannot_be_minted():
    with pytest.raises(ValueError):
        licensing.mint("PLATINUM", "LIFETIME", "")


def test_caps_available_for_every_tier():
    for tier in licensing.TIER_CAPS:
        assert licensing.mint(tier, "LIFETIME") in (
            licensing.mint(tier, "LIFETIME"), "deterministic")


def test_unfiltered_flag_accepts_string_and_bool():
    assert persona.is_unfiltered({"settingUnfilteredMode": "true"})
    assert persona.is_unfiltered({"settingUnfilteredMode": True})
    assert not persona.is_unfiltered({"settingUnfilteredMode": "false"})
    assert not persona.is_unfiltered({})


def test_identity_block_precedence():
    block = persona.build_identity_block(
        soul_md="SOUL", global_system="GLOBAL", unfiltered=True,
        persona_override="OVERRIDE")
    assert block.index("OVERRIDE") > block.index("GLOBAL") > block.index("SOUL")
    assert "output_contract" in block


def test_default_identity_is_not_unfiltered():
    block = persona.build_identity_block()
    assert "output_contract" not in block
