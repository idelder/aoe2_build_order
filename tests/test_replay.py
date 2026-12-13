"""A saved build order must reproduce its own economy (the GUI draws its chart from the replay)."""
import pytest

from aoe2opt.params import Scenario
from aoe2opt.search import Sim, _hist_list, beam_search, replay, timeline


def test_timed_replay_reproduces_the_build_order():
    sc = Scenario(civ="Vikings", target={"militia": 3, "up_75": 1}, horizon_s=3000)
    result = beam_search(sc, width=20)
    tl = timeline(sc, result.events.attrs["genome"], timed=result.events.attrs["timed"])
    assert not tl.empty
    # the last villager count of the chart equals the build order's
    n_vills = int((result.events.key == "villager").sum()) + 3
    assert tl.total_vills.iloc[-1] == n_vills


def _exact_replay(civ, target, width):
    sc = Scenario(civ=civ, target=target, horizon_s=3600)
    result = beam_search(sc, width=width, staged=False)
    sim = Sim(sc)
    s = replay(sim, result.genome)
    assert s is not None, "the beam's own build order no longer reaches the target on replay"
    assert _hist_list(s.hist) == _hist_list(result.state.hist)
    assert sim.obj(s) == result.score


def test_plain_replay_is_exact():
    """Local search re-simulates the action list, so it must reproduce the search's run exactly. Autopilot
    villagers issued as ordinary actions used to drift by float noise and later drop target units."""
    _exact_replay("Vikings", {"archer": 6, "fletching": 1}, 20)


@pytest.mark.slow
def test_plain_replay_is_exact_for_a_long_build():
    _exact_replay("Vikings", {"battering_ram": 3, "varangian_guard": 18}, 30)


def test_checkpointed_replay_matches_a_full_replay():
    """Local search resumes candidates from checkpoints of the current build order; that must be exact."""
    import math
    import random

    from aoe2opt.search import _mutate, _Replayer

    sc = Scenario(civ="Vikings", target={"archer": 6, "fletching": 1}, horizon_s=3600)
    result = beam_search(sc, width=20, staged=False)
    sim = Sim(sc)
    rp = _Replayer(sim, result.genome[0], every=4)
    s0, used, ck = rp.run(list(result.genome[1]), math.inf)
    rp.accept(used, ck)
    rng = random.Random(1)
    keys = [k for k in sim.items if k != "villager" and k in sim.allowed]
    checked = 0
    for _ in range(150):
        acts = list(rp.ref)
        _mutate(rng, sim, acts, keys)
        res = rp.run(acts, math.inf)
        full = replay(sim, (result.genome[0], acts))
        assert (res is None) == (full is None)
        if res is None:
            continue
        s, used, ck = res
        assert _hist_list(s.hist) == _hist_list(full.hist)
        assert sim.obj(s) == sim.obj(full)
        checked += 1
        if rng.random() < 0.5:
            rp.accept(used, ck)
    assert checked > 20
