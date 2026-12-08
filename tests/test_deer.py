"""Tests for the scout-pushed deer mechanic."""
import pytest

from aoe2opt.params import DEER_FIRST_S, Scenario
from aoe2opt.search import EV_DEER, Sim


@pytest.fixture(scope="module")
def sim():
    return Sim(Scenario(civ="Vikings", target={"age_feudal": 1}))


def fresh(sim):
    return sim.make_state(("sheep", "sheep", "sheep"))


def test_deer_arrive_one_per_minute_not_before_first(sim):
    s = fresh(sim)
    times = sorted(e[0] for e in s.ev if e[2] == EV_DEER)
    assert times == [DEER_FIRST_S + 60 * i for i in range(4)]  # Arabia has 4 deer

    sim.advance(s, DEER_FIRST_S - 1)
    assert s.alive["deer"] == 0 and s.left["deer"] == 0
    sim.advance(s, DEER_FIRST_S + 1)
    assert s.alive["deer"] == 1 and "deer" in sim.eligible(s)


def test_gatherers_collect_deer_food(sim):
    s = fresh(sim)
    s.vills = {"deer": 5}
    sim.advance(s, DEER_FIRST_S)
    before = s.res[0]
    sim.advance(s, DEER_FIRST_S + 100)
    assert s.res[0] - before > 100


def test_arena_has_three_deer():
    arena = Sim(Scenario(civ="Vikings", target={"age_feudal": 1}, map_name="Arena"))
    assert "deer" in arena.sources
    s = arena.make_state(("sheep",))
    assert sum(1 for e in s.ev if e[2] == EV_DEER) == 3
