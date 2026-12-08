"""A saved build order must reproduce its own economy (the GUI draws its chart from the replay)."""
from aoe2opt.params import Scenario
from aoe2opt.search import beam_search, timeline


def test_timed_replay_reproduces_the_build_order():
    sc = Scenario(civ="Vikings", target={"militia": 3, "up_75": 1}, horizon_s=3000)
    result = beam_search(sc, width=20)
    tl = timeline(sc, result.events.attrs["genome"], timed=result.events.attrs["timed"])
    assert not tl.empty
    # the last villager count of the chart equals the build order's
    n_vills = int((result.events.key == "villager").sum()) + 3
    assert tl.total_vills.iloc[-1] == n_vills
