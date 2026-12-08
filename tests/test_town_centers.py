"""Tests for extra Town Centers."""
from aoe2opt.params import SECONDARY_TC_WALK_MULT, Limits, Scenario
from aoe2opt.search import EV_BLD, EV_VARR, Sim


def make(target, **kw):
    return Sim(Scenario(civ="Vikings", target=target, **kw))


def test_extra_town_centers_are_allowed_only_in_late_builds():
    early = make({"age_feudal": 1})
    late = make({"age_imperial": 1})
    assert early.limit["town_center"] == Limits().max_town_centers - 1 and "town_center" not in early.allowed
    assert "town_center" in late.allowed


def test_limit_is_configurable():
    assert make({"age_imperial": 1}, limits=Limits(max_town_centers=1)).limit["town_center"] == 0


def test_villager_target_is_a_total_including_starting_villagers():
    sim = make({"villager": 10})
    assert sim.targets["villager"] == 10 - sim.start_vills
    assert sim.limit["villager"] >= sim.targets["villager"]
    assert make({"villager": 150}).limit["villager"] >= 150 - 3
    assert "villager" not in make({"villager": 2, "age_feudal": 1}).targets  # already satisfied


def test_town_center_target_is_a_total_and_forces_extras():
    sim = make({"town_center": 3})
    assert sim.targets["town_center"] == 2 and sim.limit["town_center"] == Limits().max_town_centers - 1
    assert "age_castle" in sim.needed  # a Town Center needs Castle Age
    assert "town_center" not in make({"town_center": 1, "age_feudal": 1}).targets  # the starting one counts


def second_tc_state():
    sim = make({"age_imperial": 1})
    s = sim.make_state(("sheep",) * 3)
    s.res = [5000.0] * 4
    s.techs.update({"age_feudal", "age_castle"})
    assert sim.issue(s, "town_center")
    done = next(e[0] for e in s.ev if e[2] == EV_BLD and e[3] == "town_center")
    sim.advance(s, done)
    return sim, s


def test_second_town_center_adds_production_population_and_farms():
    sim, s = second_tc_state()
    assert len(s.free["town_center"]) == 2
    assert sim.pop_cap(s) == 5 * s.bld.get("house", 0) + 10
    assert sim.farm_capacity(s) == 16


def test_villagers_from_a_secondary_town_center_walk_half_as_far():
    sim, s = second_tc_state()
    s.free["town_center"][0] = s.t + 1000  # the starting Town Center is busy, so the extra one trains
    t0 = s.t
    assert sim.issue(s, "villager", "sheep")
    arrive = max(e[0] for e in s.ev if e[2] == EV_VARR and e[3] == "sheep") - t0
    train = sim.items["villager"].time / sim.speed_at(s, sim.items["villager"])
    assert abs(arrive - (train + sim.map.walk_s["sheep"] * SECONDARY_TC_WALK_MULT)) < 1e-6
