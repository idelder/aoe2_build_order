"""Boar lure timing and the Black Forest map."""
from aoe2opt.params import FIRST_LURE_S, MAPS, Scenario
from aoe2opt.search import Sim


def make(map_name):
    return Sim(Scenario(civ="Vikings", target={"age_feudal": 1}, map_name=map_name))


def test_boars_cannot_be_lured_before_they_are_scouted():
    sim = make("Arabia (deer)")
    s = sim.make_state(("sheep",) * 3)
    sim.lure(s)
    time, key, _ = s.hist[1]
    assert key == "lure" and time == FIRST_LURE_S and s.t == FIRST_LURE_S


def test_black_forest_boars_are_known_from_the_start():
    sim = make("Black Forest")
    assert MAPS["Black Forest"].first_lure_s == 0
    s = sim.make_state(("sheep",) * 3)
    sim.lure(s)
    assert s.t == 0
    # stragglers are as on Arabia; the unlimited forest is the woodline, a longer walk away
    assert s.left["wood_tc"] == MAPS["Arabia (deer)"].caps["wood_tc"]
    assert MAPS["Black Forest"].walk_s["wood_tc"] == MAPS["Arabia (deer)"].walk_s["wood_tc"]
    assert MAPS["Black Forest"].walk_s["wood"] > MAPS["Arabia (deer)"].walk_s["wood"]
