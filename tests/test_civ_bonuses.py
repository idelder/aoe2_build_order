"""Civ availability and civ bonuses: each check isolates one effect in the simulator."""
import pytest

from aoe2opt.catalog import build_catalog, civ_names
from aoe2opt.params import Scenario
from aoe2opt.search import Sim

FOOD, WOOD, GOLD, STONE = range(4)


def _idle_state(civ, target=None, res=5000.0):
    """A state with plenty of resources and nobody gathering, so resource changes come only from bonuses."""
    sim = Sim(Scenario(civ=civ, target=target or {"age_castle": 1}, horizon_s=3600, no_idle_tc=False))
    s = sim.make_state(("sheep",) * (sim.start_vills))
    s.vills = {}
    s.res = [res] * 4
    return sim, s


def _research(sim, s, key, wait=400.0):
    before = list(s.res)
    assert sim.issue(s, key)
    sim.advance(s, s.t + wait)
    return [a - b for a, b in zip(s.res, before, strict=True)]


# ---- availability -------------------------------------------------------------------------------------------------

def test_unavailable_nodes_are_not_offered():
    assert "stable" not in build_catalog("Aztecs")
    assert "paladin" not in build_catalog("Vikings")
    assert "farm" not in build_catalog("Khitans")
    assert "crop_rotation" not in build_catalog("Turks")


@pytest.mark.parametrize("civ", civ_names())
def test_every_civ_has_food_wood_gold_and_stone_drop_offs(civ):
    sim = Sim(Scenario(civ=civ, target={"age_castle": 1}))
    for src in ("farm", "wood", "gold", "stone"):
        assert src in sim.sources, f"{civ} cannot gather {src}"


def test_settlement_counts_as_two_buildings_for_feudal_age():
    sim, s = _idle_state("Incas")
    s.bld["mill"] = 1  # one Settlement, nothing else
    assert sim._prereq_ok(s, sim.items["age_feudal"])
    vik, v = _idle_state("Vikings")
    v.bld["mill"] = 1
    assert not vik._prereq_ok(v, vik.items["age_feudal"])


def test_khitan_pasture_replaces_the_farm():
    sim = Sim(Scenario(civ="Khitans", target={"age_castle": 1}))
    assert sim.items["farm"].name == "Pasture"
    assert sim.vills_per_farm == 2 and sim.farm_base == 345


# ---- bonuses ------------------------------------------------------------------------------------------------------

def test_ethiopians_receive_resources_on_reaching_an_age():
    sim, s = _idle_state("Ethiopians")
    s.bld.update(mill=1, lumber_camp=1)
    d = _research(sim, s, "age_feudal")
    assert d[FOOD] == pytest.approx(-500 + 100) and d[GOLD] == pytest.approx(100)


def test_bengali_town_center_spawns_villagers_on_age_up():
    sim, s = _idle_state("Bengalis")
    s.bld.update(mill=1, lumber_camp=1)
    _research(sim, s, "age_feudal", wait=200)
    assert s.own.get("villager", 0) == 2


def test_spanish_gain_gold_per_technology():
    sim, s = _idle_state("Spanish", target={"loom": 1})
    d = _research(sim, s, "loom", wait=60)
    assert d[GOLD] == pytest.approx(-50 + 20)


def test_wei_get_a_villager_per_economic_upgrade():
    sim, s = _idle_state("Wei")
    s.techs.add("age_feudal")
    _research(sim, s, "wheelbarrow", wait=120)
    assert s.own.get("villager", 0) == 1


def test_goths_loom_is_instant_but_not_free():
    sim = Sim(Scenario(civ="Goths", target={"loom": 1}))
    assert sim.items["loom"].time == 0 and sim.items["loom"].cost["Gold"] == 50


def test_goth_infantry_discount_depends_on_age():
    sim, s = _idle_state("Goths", target={"militia": 1})
    base = build_catalog("Goths")["militia"].cost["Food"]
    assert sim.cost_of(s, sim.items["militia"])["Food"] == pytest.approx(base * 0.85)
    s.techs.add("age_feudal")
    assert sim.cost_of(s, sim.items["militia"])["Food"] == pytest.approx(base * 0.80)


def test_jurchen_meat_does_not_decay():
    assert all(rot == 0 for _, rot in Sim(Scenario(civ="Jurchens", target={"age_castle": 1})).animals.values())


def test_saxon_mill_grants_food_and_stone():
    sim, s = _idle_state("Saxons")
    s.vills = {"wood_tc": 1}  # a builder; it gathers wood only
    d = _research(sim, s, "mill", wait=120)
    assert d[FOOD] == pytest.approx(35) and d[STONE] == pytest.approx(10)


def test_portuguese_foragers_also_gather_wood():
    sim, s = _idle_state("Portuguese")
    s.bld["berry_mill"] = 1
    s.vills = {"berries": 5}
    s.res = [0.0] * 4
    sim.advance(s, 100.0)
    assert s.res[WOOD] == pytest.approx(0.33 * s.res[FOOD])
