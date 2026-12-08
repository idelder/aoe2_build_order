"""Tests for the configurable simulator limits."""
from aoe2opt.params import FARMS_PER_DROPOFF, Limits, Scenario
from aoe2opt.search import Sim


def test_mill_limit_follows_farm_limit():
    assert Limits().max_farm_mills == -(-Limits().max_farms // FARMS_PER_DROPOFF)
    assert Limits(max_farms=17).max_farm_mills == 3


def test_limits_reach_the_simulator():
    sim = Sim(Scenario(civ="Vikings", target={"age_feudal": 1}, limits=Limits(max_farms=16, max_villagers=50)))
    assert sim.limit["farm"] == 16 and sim.limit["villager"] == 50
    assert sim.limit["mill"] == 2 and sim.limit["berry_mill"] == 1
