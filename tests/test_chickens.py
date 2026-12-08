"""Tests for the Arabia chicken variant."""
from aoe2opt.params import CHICKEN_FOOD, MAPS, Scenario
from aoe2opt.search import EV_DEER, Sim

CHICKEN_MAP = "Arabia (chickens)"


def make(map_name):
    return Sim(Scenario(civ="Vikings", target={"age_feudal": 1}, map_name=map_name))


def test_chicken_map_has_chickens_and_no_deer():
    sim = make(CHICKEN_MAP)
    assert "chicken" in sim.sources and "deer" not in sim.sources
    assert "chicken" not in make("Arabia (deer)").sources


def test_chickens_available_from_the_start_and_rot():
    sim = make(CHICKEN_MAP)
    s = sim.make_state(("sheep", "sheep", "sheep"))
    n = round(MAPS[CHICKEN_MAP].caps["chicken"] / CHICKEN_FOOD)
    assert s.alive["chicken"] == n and not any(e[2] == EV_DEER for e in s.ev)
    assert "chicken" in sim.eligible(s)

    s.vills = {"chicken": 4}
    sim.advance(s, 60)
    assert s.res[0] > 100 and s.rotted["chicken"] > 0


def test_chicken_mill_is_optional_and_speeds_up_chickens():
    sim = make(CHICKEN_MAP)
    assert sim.src_bld["chicken"] is None and "chicken_mill" in sim.items
    assert "chicken_mill" not in make("Arabia (deer)").items
    s = sim.make_state(("sheep",) * 3)
    far = sim.vrate(s, "chicken")
    s.bld["chicken_mill"] = 1
    assert sim.vrate(s, "chicken") > far  # 2 tiles to the Mill instead of 8 to the Town Center


def test_each_mill_serves_only_its_own_source():
    sim = make(CHICKEN_MAP)
    assert sim.src_bld["berries"] == "berry_mill" and sim.src_bld["farm"] == "mill"
    s = sim.make_state(("sheep",) * 3)
    s.bld["chicken_mill"] = 1  # does not unlock berries
    assert "chicken" in sim.eligible(s) and "berries" not in sim.eligible(s)
    s.bld["mill"] = 1  # a plain farm Mill does not unlock berries either
    assert "berries" not in sim.eligible(s)
    s.bld["berry_mill"] = 1
    assert "berries" in sim.eligible(s)


def test_farms_limited_to_eight_per_dropoff():
    sim = make("Arabia (deer)")
    s = sim.make_state(("sheep",) * 3)
    assert sim.farm_capacity(s) == 8  # the Town Center alone
    s.bld["mill"] = 2
    s.bld["berry_mill"] = 1
    assert sim.farm_capacity(s) == 8 * 4
