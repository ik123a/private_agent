"""First-run wizard selection logic.

The wizard's whole value is picking a model the buyer's machine can actually
run. These tests pin that decision so a catalogue edit cannot silently start
recommending a 14B to someone on 8GB of RAM.
"""
import pytest

import firstrun
from firstrun import Candidate, Hardware


def hardware(vram=0.0, ram=32.0, disk=200.0):
    return Hardware(
        gpu_name="Test GPU" if vram else "",
        vram_total_gb=vram,
        vram_usable_gb=max(0.0, vram - 0.6),
        ram_total_gb=ram,
        ram_usable_gb=max(0.0, ram - 4.5),
        disk_free_gb=disk,
    )


def candidate(total_gb, speed, fit="OPTIMAL_GPU", feasible=True):
    return Candidate(
        model_id=f"test/{total_gb}", name=f"{total_gb}GB model",
        tag=f"test:{total_gb}", vram_gb=total_gb, ram_gb=0.0,
        speed=speed, fit=fit, feasible=feasible)


def test_tag_extracted_from_install_command():
    assert firstrun._tag_from_command("ollama run qwen2.5:7b-instruct-q4_K_M") \
        == "qwen2.5:7b-instruct-q4_K_M"


def test_tag_passthrough_when_command_is_bare():
    assert firstrun._tag_from_command("qwen2.5:7b") == "qwen2.5:7b"


def test_gpu_optimal_keeps_catalogue_speed():
    assert firstrun.effective_speed(candidate(5.0, 58.0), hardware(vram=8.0)) == 58.0


def test_hybrid_penalised_but_not_destroyed():
    speed = firstrun.effective_speed(candidate(9.0, 40.0, fit="HYBRID"),
                                     hardware(vram=8.0))
    assert 15.0 < speed < 40.0


def test_cpu_only_quarters_the_speed():
    speed = firstrun.effective_speed(candidate(5.0, 60.0, fit="HYBRID"),
                                     hardware(vram=0.0))
    assert speed == pytest.approx(15.0)


def test_rank_prefers_largest_model_that_stays_responsive():
    pool = [
        candidate(14.0, 60.0, fit="HYBRID"),   # 15 tok/s on CPU
        candidate(9.0, 52.0, fit="HYBRID"),    # 13 tok/s
        candidate(7.0, 56.0, fit="HYBRID"),    # 14 tok/s
        candidate(20.0, 20.0, fit="HYBRID"),   # 5 tok/s - too slow
    ]
    ordered = firstrun.rank(pool, hardware(vram=0.0))
    assert ordered[0].total == 14.0
    assert ordered[-1].total == 20.0  # the unusable one sinks to the bottom


def test_rank_falls_back_to_fastest_when_nothing_is_comfortable():
    pool = [candidate(20.0, 8.0, fit="HYBRID"), candidate(30.0, 4.0, fit="HYBRID")]
    ordered = firstrun.rank(pool, hardware(vram=0.0))
    assert ordered[0].speed == 8.0


def test_infeasible_models_never_ranked():
    pool = [candidate(40.0, 100.0, feasible=False), candidate(5.0, 30.0)]
    assert all(c.feasible for c in firstrun.rank(pool, hardware()))


def test_ranking_is_empty_for_empty_pool():
    assert firstrun.rank([], hardware()) == []


def test_disk_gate_rejects_models_that_cannot_fit():
    pool = firstrun.candidates(hardware(vram=24.0, ram=64.0, disk=10.0))
    assert not any(c.fit == "NO_DISK" and c.feasible for c in pool)
    assert any(c.fit == "NO_DISK" for c in pool)


def test_interactive_choice_is_bounded():
    pool = [candidate(7.0, 50.0), candidate(9.0, 45.0), candidate(14.0, 30.0),
            candidate(13.0, 28.0), candidate(20.0, 10.0, fit="HYBRID")]
    ordered = firstrun.rank(pool, hardware(vram=8.0))
    assert len(ordered) <= len(pool)
    assert ordered[0] is not ordered[-1]


def test_best_model_drive_returns_a_real_volume():
    drive, free = firstrun.best_model_drive()
    assert 0 <= free
    assert drive.exists() or str(drive) in {"C:\\", "/"}
