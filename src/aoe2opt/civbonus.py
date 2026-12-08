"""Convert the researched civ bonus data (aoe2opt/data/civ_bonuses.json) into the simulator's Civ model.

Only economy-relevant effects the simulator can express are converted; everything else is listed in
Civ.unmodelled so it is visible rather than silently ignored. The JSON comes from the in-game civ
help strings (aoe2techtree data), each entry carrying its exact source wording in `raw`.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

from .catalog import DATA_DIR
from .params import RAW_SOURCES, Civ

JSON_FILE = DATA_DIR / "civ_bonuses.json"
ALL_SOURCES = list(RAW_SOURCES)
GATHER_TARGETS = {
    "sheep": ["sheep"], "boar_deer_hunt": ["boar", "deer"], "berries": ["berries"], "farm": ["farm"],
    "wood": ["wood", "wood_tc"], "gold": ["gold"], "stone": ["stone"],
    "all_food": ["sheep", "boar", "deer", "chicken", "berries", "farm"], "all": ALL_SOURCES,
}
BUILDING_TARGETS = {
    "farm": ["farm"], "town_center": ["town_center"], "castle": ["castle"], "market": ["market"],
    "blacksmith": ["blacksmith"], "university": ["university"],
    "archery_range": ["archery_range"], "stable": ["stable"], "mill": ["mill"],
    "lumber_camp": ["lumber_camp"], "mining_camp": ["mining_camp"], "all": ["*building*"],
}
FREE_ALIASES = {
    "gold/stone mining + shaft mining techs": ["Gold Mining", "Gold Shaft Mining", "Stone Mining",
                                               "Stone Shaft Mining"],
    "man-at-arms/long swordsman/two-handed swordsman/champion": [
        "Upgrade: Man-at-Arms", "Upgrade: Long Swordsman", "Upgrade: Two-Handed Swordsman",
        "Upgrade: Champion"],
    "scout cavalry upgrades (light cavalry, hussar)": ["Upgrade: Light Cavalry", "Upgrade: Hussar"],
    "pikeman": ["Upgrade: Pikeman"],
}
RES_NAMES = {"food": "Food", "wood": "Wood", "gold": "Gold", "stone": "Stone"}


def _free_names(tech: str) -> list[str]:
    key = tech.strip().lower()
    if key in FREE_ALIASES:
        return FREE_ALIASES[key]
    return [t.strip() for t in re.split(r"[/,]", tech) if t.strip()]


@lru_cache(maxsize=1)
def _raw() -> dict:
    with open(JSON_FILE, encoding="utf-8") as f:
        return json.load(f)


def load_civ(name: str) -> Civ:
    v = _raw().get(name)
    if v is None:
        return Civ(name)
    civ = Civ(name)
    unmodelled: list[str] = []

    st = v["start"]
    civ.start_res_add = {RES_NAMES[k]: st[k] for k in RES_NAMES if st.get(k)}
    civ.extra_start_vills = int(st.get("extra_villagers") or 0)
    if st.get("extra_scouts"):
        unmodelled.append(f"extra starting scouts: {st['extra_scouts']}")

    for g in v["gather"]:
        mult = g.get("multiplier")
        targets = GATHER_TARGETS.get(g["target"])
        if not isinstance(mult, (int, float)) or targets is None:
            unmodelled.append(g.get("raw", str(g)))
            continue
        for s in targets:
            civ.gather_mult[s] = civ.gather_mult.get(s, 1.0) * float(mult)

    vi = v["villager"]
    if vi.get("carry_capacity"):
        civ.carry_add = int(vi["carry_capacity"])
    if vi.get("cost_multiplier_by_age"):
        civ.villager_cost_by_age = dict(vi["cost_multiplier_by_age"])
    elif isinstance(vi.get("cost_multiplier"), (int, float)) and vi["cost_multiplier"] != 1:
        civ.villager_cost_by_age = {a: vi["cost_multiplier"] for a in ("dark", "feudal", "castle", "imperial")}
    if vi.get("train_time_multiplier") not in (None, 1, 1.0):
        civ.train_time_mult["villager"] = float(vi["train_time_multiplier"])
    if vi.get("walk_speed_multiplier") not in (None, 1, 1.0):
        unmodelled.append(f"villager walk speed x{vi['walk_speed_multiplier']} (age-dependent in game)")

    for b in v["building_cost"]:
        if b.get("from_age") == "imperial":
            continue  # builds in our horizon are Castle Age or earlier in practice
        keys = [k for part in b["building"].split("|") for k in BUILDING_TARGETS.get(part, [])]
        if not keys:
            unmodelled.append(b.get("raw", str(b)))
            continue
        res = list(RES_NAMES.values()) if b["resource"] == "all" else [RES_NAMES.get(b["resource"], "")]
        if isinstance(b.get("multiplier"), (int, float)):
            for k in keys:
                for r in res:
                    civ.cost_mult.setdefault(k, {})[r] = float(b["multiplier"])
        else:  # flat amounts such as "-100 wood": parse them out of the wording
            m = re.search(r"-(\d+)\s*(wood|stone|gold|food)", b.get("raw", ""))
            if m:
                for k in keys:
                    civ.cost_flat.setdefault(k, {})[RES_NAMES[m.group(2)]] = -float(m.group(1))
            else:
                unmodelled.append(b.get("raw", str(b)))

    for p in v["production_speed"]:
        mult = p.get("multiplier")
        if "town_center" in p["building"] and isinstance(mult, (int, float)):
            civ.tc_speed[p["from_age"]] = float(mult)
        elif p["building"] == "military_production" and isinstance(mult, (int, float)):
            civ.mil_speed = float(mult)
        else:
            unmodelled.append(p.get("raw", str(p)))

    au = v["age_up"]
    cost = {RES_NAMES[k]: m for k, m in au["cost_multiplier_by_resource"].items() if m != 1}
    if cost:
        civ.age_cost_mult["imperial" if "Imperial Age only" in (au.get("notes") or "") else "all"] = cost
    if au.get("time_multiplier") not in (None, 1, 1.0):
        civ.age_time_mult = float(au["time_multiplier"])

    names: list[str] = []
    for f in v["free_or_auto_techs"]:
        if f.get("effect") == "free":
            names += _free_names(f["tech"])
    civ.free_names = tuple(names)

    consumed = []
    for line in v.get("all_bonus_lines_raw", []):
        if re.search(r"No buildings required to advance", line):
            civ.no_age_buildings = True
        elif re.search(r"Farmers don't require Mills", line):
            civ.farm_no_mill = True
        elif re.search(r"Do not need houses", line):
            civ.no_houses = True
        elif m := re.search(r"Town Centers .*provide \+(\d+) population", line):
            civ.tc_pop_extra = int(m.group(1))
        elif m := re.search(r"Houses .*provide \+(\d+) population", line):
            civ.house_pop_extra = int(m.group(1))
        elif m := re.search(r"Builders work \+(\d+)% faster", line):
            civ.build_speed = 1 + int(m.group(1)) / 100
        elif re.search(r"Each Town Center provides \+100 food", line):
            civ.start_res_add["Food"] = civ.start_res_add.get("Food", 0) + 100
        elif m := re.search(r"Resources last \+(\d+)% longer", line):
            civ.resource_mult = 1 + int(m.group(1)) / 100
        else:
            continue
        consumed.append(line)
    for item in v.get("other_econ", []):
        raw = item.get("raw") if isinstance(item, dict) else str(item)
        if raw and raw not in consumed:
            unmodelled.append(raw)
    civ.unmodelled = tuple(dict.fromkeys(unmodelled))
    return civ
