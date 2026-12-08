"""End-to-end checks: the optimiser must find a build order for a spread of targets."""
import pytest

from aoe2opt.params import Scenario
from aoe2opt.search import optimize

CASES = [
    ("Vikings", {"age_feudal": 1}),
    ("Vikings", {"militia": 3, "up_75": 1}),
    ("Vikings", {"archer": 6, "fletching": 1}),
    ("Vikings", {"battering_ram": 3, "varangian_guard": 18}),
    ("Mongols", {"scout": 6, "bloodlines": 1}),
    ("Aztecs", {"militia": 10}),
    ("Khmer", {"age_castle": 1}),
    ("Turks", {"scout": 5, "janissary": 10}),
]


@pytest.mark.slow
@pytest.mark.parametrize("civ,target", CASES, ids=[f"{c}-{'+'.join(t)}" for c, t in CASES])
def test_optimizer_finds_a_build_order(civ, target):
    result = optimize(Scenario(civ=civ, target=target, horizon_s=3600), beam_widths=(20,), ls_seconds=2)
    assert result.finish_s is not None and 0 < result.finish_s < 3600
    assert not result.events.empty


def test_feudal_click_is_realistic():
    result = optimize(Scenario(civ="Vikings", target={"age_feudal": 1}), beam_widths=(20,), ls_seconds=3)
    assert 450 < result.finish_s < 650  # community build orders reach Feudal around 8:50-9:30
