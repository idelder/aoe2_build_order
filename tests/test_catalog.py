"""Catalogue and civ-bonus loading sanity checks."""
import pytest

from aoe2opt.catalog import build_catalog, civ_names, resolve_targets
from aoe2opt.params import civ_bonus


def test_all_civs_load():
    names = civ_names()
    assert len(names) >= 50
    for name in names:
        assert "villager" in build_catalog(name)
        civ_bonus(name)


def test_vikings_have_varangian_guard_at_barracks():
    item = build_catalog("Vikings")["varangian_guard"]
    assert item.at == "barracks"


def test_resolve_unknown_target_raises():
    items = build_catalog("Vikings")
    with pytest.raises(KeyError):
        resolve_targets({"not_a_real_item": 1}, items)
