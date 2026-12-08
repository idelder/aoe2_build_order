"""Tests for the walk to a building site."""
from aoe2opt.params import BUILD_WALK_S, Scenario
from aoe2opt.search import EV_BLD, Sim


def completion_delay(item):
    sim = Sim(Scenario(civ="Vikings", target={"age_feudal": 1}))
    s = sim.make_state(("wood_tc",) * 3)
    s.res = [5000.0] * 4
    s.bld["mill"] = 1  # farms need a Mill
    start = s.t
    assert sim.issue(s, item)
    done = next(e[0] for e in s.ev if e[2] == EV_BLD and e[3] == item)
    return done - start - (sim.items[item].time), s


def test_buildings_pay_the_walk_but_houses_and_farms_do_not():
    delay, _ = completion_delay("lumber_camp")
    assert abs(delay - BUILD_WALK_S) < 1e-6
    for item in ("house", "farm"):
        delay, _ = completion_delay(item)
        assert abs(delay) < 1e-6


def test_no_walk_while_same_type_is_being_built():
    sim = Sim(Scenario(civ="Vikings", target={"age_feudal": 1}))
    s = sim.make_state(("wood_tc",) * 4)
    s.res = [5000.0] * 4
    sim.issue(s, "lumber_camp")
    t0 = s.t
    sim.issue(s, "lumber_camp")
    second = min(e[0] for e in s.ev if e[2] == EV_BLD) - t0  # the second camp finishes first: it skips the walk
    assert abs(second - sim.items["lumber_camp"].time) < 1e-6  # no walk for the second one


def test_builder_returns_to_work_without_a_walk_back():
    sim = Sim(Scenario(civ="Vikings", target={"age_feudal": 1}))
    s = sim.make_state(("wood_tc",) * 3)
    s.res = [5000.0] * 4
    sim.issue(s, "lumber_camp")
    done = max(e[0] for e in s.ev)
    sim.advance(s, done)
    assert s.vills["wood_tc"] == 3


def test_military_building_builders_walk_back_unless_building_again():
    sim = Sim(Scenario(civ="Vikings", target={"age_feudal": 1}))
    s = sim.make_state(("wood_tc",) * 3)
    s.res = [5000.0] * 4
    s.techs.add("age_feudal")
    s.own["age_feudal"] = 1
    sim.issue(s, "barracks")
    built = min(e[0] for e in s.ev if e[2] == EV_BLD)
    sim.advance(s, built)
    assert s.vills["wood_tc"] == 2  # still walking back to the wood
    sim.advance(s, built + BUILD_WALK_S)
    assert s.vills["wood_tc"] == 3

    s2 = sim.make_state(("wood_tc",) * 3)
    s2.res = [5000.0] * 4
    s2.techs.add("age_feudal")
    s2.own["age_feudal"] = 1
    sim.issue(s2, "barracks")
    built = min(e[0] for e in s2.ev if e[2] == EV_BLD)
    sim.advance(s2, built + 1.0)
    t0 = s2.t
    sim.issue(s2, "archery_range")  # the next task is a building: no walk to it
    done = min(e[0] for e in s2.ev if e[2] == EV_BLD)
    assert abs(done - t0 - sim.items["archery_range"].time) < 1e-6
