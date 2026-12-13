"""Helpers shared by the simulator: scenario item selection and civ cost adjustments."""
from __future__ import annotations

from dataclasses import replace

from .catalog import AGE_ADVANCE_REQ, AGES, RES, Item
from .params import BERRY_MILL, CHICKEN_MILL, MAPS, Scenario, civ_bonus

# Three kinds of Mill, all supporting farms: `mill` (any number, farms only), `berry_mill` (the only drop-off
# for berries) and `chicken_mill` (the only drop-off for chickens, on chicken maps). Each is a separate building.
MILL_KEYS = ("mill", BERRY_MILL, CHICKEN_MILL)
ECON_BASE = ["villager", "house", "mill", BERRY_MILL, CHICKEN_MILL, "lumber_camp", "mining_camp", "farm",
             "town_center"]  # extra Town Centers only become available once the target reaches Castle Age
AGE_ITEMS = [f"age_{k}" for k, *_ in AGES]
MILITARY_BUILDINGS = {"barracks", "archery_range", "stable", "siege_workshop", "castle"}


def add_map_buildings(items: dict[str, Item], map_name: str | None = None) -> None:
    """Add the berry Mill and (on maps that need it) the chicken Mill as copies of the Mill.

    `map_name=None` adds both (used by the GUI to name and draw them)."""
    if "mill" not in items:
        return
    kind = items["mill"].name.split(" (")[0]  # "Mill", or "Settlement" for civs that build Settlements
    wanted = [(BERRY_MILL, f"{kind} (berries)")]
    if map_name is None or any(b == CHICKEN_MILL for b, _ in MAPS[map_name].near_dropoff.values()):
        wanted.append((CHICKEN_MILL, f"{kind} (chickens)"))
    for key, label in wanted:
        items[key] = replace(items["mill"], key=key, name=label, cost=dict(items["mill"].cost))


def _apply_civ(items: dict[str, Item], sc: Scenario) -> None:
    """Bake the civ's static cost / time bonuses into the (per-scenario) item copies."""
    civ = civ_bonus(sc.civ)
    by_name = {it.name.lower(): k for k, it in items.items()}
    free = {by_name[n.lower()] for n in civ.free_names if n.lower() in by_name}
    for k, it in items.items():
        bonus_key = "mill" if k in MILL_KEYS else k  # extra Mills share the Mill's civ discounts
        mult = dict(civ.cost_mult.get("*building*", {})) if it.kind == "building" else {}
        mult.update(civ.cost_mult.get(bonus_key, {}))
        for r, m in mult.items():
            it.cost[r] *= m
        for r, delta in civ.cost_flat.get(bonus_key, {}).items():
            it.cost[r] = max(0.0, it.cost[r] + delta)
        if it.kind == "age":
            for r, m in {**civ.age_cost_mult.get("all", {}), **civ.age_cost_mult.get(k[4:], {})}.items():
                it.cost[r] *= m
            it.time *= civ.age_time_mult
        if it.kind == "building":
            it.time /= civ.build_speed
        if it.kind == "unit" and k != "villager" and it.at in MILITARY_BUILDINGS:
            it.time /= civ.mil_speed
        it.time *= civ.train_time_mult.get(k, 1.0)
        if k in free or k in civ.free_items:
            it.cost = {r: 0.0 for r in RES}


def _closure(items: dict[str, Item], seeds: list[str]) -> set[str]:
    """Everything needed (producers, prerequisites, age-up buildings) to build the seed items."""
    need, stack = set(), list(seeds)
    while stack:
        k = stack.pop()
        if k in need or k not in items:
            continue
        need.add(k)
        it = items[k]
        stack += it.reqs
        if it.at and it.at != "town_center":  # the starting Town Center needs no prerequisites
            stack.append(it.at)
        if it.age > 0:
            stack.append(AGE_ITEMS[it.age - 1])
        if it.kind == "age":
            for bset, _ in AGE_ADVANCE_REQ.get(it.key[4:], []):
                stack += list(bset)
    return need
