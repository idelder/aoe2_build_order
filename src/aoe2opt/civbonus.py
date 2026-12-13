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
    # regional drop-offs, modelled as copies in the Mill / camp roles (see catalog.REGIONAL_DROPOFF)
    "settlement": ["mill", "lumber_camp", "mining_camp"], "mule_cart": ["lumber_camp", "mining_camp"],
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
AGE_ORDER = ("dark", "feudal", "castle", "imperial")
# unit-cost categories the simulator can resolve to units (see Sim._unit_category); others stay unmodelled
UNIT_CATEGORIES = {"all", "infantry", "foot_archer", "ranged_soldiers", "cavalry_archer", "camel_rider", "skirmisher",
                   "spearman_line", "military", "scout_cavalry_line", "siege_weapons", "siege_workshop_units",
                   "stable_units", "gunpowder"}
ARCHER_SMITH_TECHS = ("fletching", "bodkin_arrow", "bracer", "padded_archer", "leather_archer", "ring_archer")
MILITARY_PRODUCTION = ("barracks", "archery_range", "stable", "siege_workshop", "castle")
# Resources some civs get on top of what their villagers gather (sources: civ pages and patch notes; see
# docs/calibration.md): Portuguese foragers 0.33 wood per food (update 73855), Shu lumberjacks 0.07 food per wood
# (update 162286), Varangian shepherds and hunters 0.1 gold per food, Polish stone miners 0.333 gold per stone.
BYPRODUCTS = {
    r"Foragers generate wood in addition to food": {"berries": ("Wood", 0.33)},
    r"Lumberjacks generate food in addition to wood": {"wood": ("Food", 0.07), "wood_tc": ("Food", 0.07)},
    r"Shepherding, fishing, and hunting also generate gold": {
        "sheep": ("Gold", 0.1), "boar": ("Gold", 0.1), "deer": ("Gold", 0.1), "chicken": ("Gold", 0.1)},
    r"Stone Miners generate gold in addition to stone": {"stone": ("Gold", 1 / 3)},
}
FOLWARK_SHARE = 0.10  # Folwark: a farm built beside it pays 10% of its food at once (update 153015)
GURJARA_BUSH_FOOD = 175.0  # Gurjaras: 2 extra forage bushes by the Town Center, 175 food each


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

    rules: dict = {}
    for u in v.get("unit_cost", []):
        mult, cats = u.get("multiplier"), u["unit_or_line"].split("|")
        if not isinstance(mult, (int, float)) or not all(c in UNIT_CATEGORIES for c in cats):
            unmodelled.append(u.get("raw", str(u)))
            continue
        # a bonus worded without an Age applies from the start
        age = u.get("from_age") if re.search(r"Age", u.get("raw", "")) else "dark"
        res = None if u["resource"] == "all" else (RES_NAMES[u["resource"]],)
        for c in cats:
            rules.setdefault((c, res), {})[age or "dark"] = float(mult)
    civ.unit_cost = tuple((c, res, ages) for (c, res), ages in rules.items())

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
            civ.build_grant.setdefault("town_center", {})["Food"] = 100.0
        elif m := re.search(r"Resources last \+(\d+)% longer", line):
            civ.resource_mult = 1 + int(m.group(1)) / 100
        elif not _more_bonuses(civ, line):
            continue
        consumed.append(line)
    for item in v.get("other_econ", []):
        raw = item.get("raw") if isinstance(item, dict) else str(item)
        if raw and raw not in consumed:
            unmodelled.append(raw)
    civ.unmodelled = tuple(dict.fromkeys(unmodelled))
    return civ


def _ages(text: str, values: list[float]) -> dict:
    """'-5/10/15% in Feudal/Castle/Imperial Age' -> {feudal: .95, castle: .9, imperial: .85} (values are the cuts)."""
    m = re.search(r"in ((?:Dark|Feudal|Castle|Imperial)(?:/(?:Dark|Feudal|Castle|Imperial))*) Age", text)
    if not m:
        return {"dark": 1 - values[0] / 100}
    return {a.lower(): 1 - v / 100 for a, v in zip(m.group(1).split("/"), values, strict=True)}


def _more_bonuses(civ: Civ, line: str) -> bool:
    """Economy bonuses beyond the JSON schema, read from the in-game wording. Returns True if the line was used."""
    tc = list(civ.tech_cost)
    for pat, effect in BYPRODUCTS.items():
        if re.search(pat, line):
            civ.byproduct.update(effect)
            return True
    if re.search(r"Pastures replace Farms", line):
        pass  # the catalog and simulator model Pastures (Sim.pasture)
    elif m := re.search(r"Villagers move \+(\d+)% faster in Dark Age, \+(\d+)% faster starting in Feudal Age", line):
        civ.villager_speed = {"dark": 1 + int(m.group(1)) / 100, "feudal": 1 + int(m.group(2)) / 100}
    elif re.search(r"Blacksmith upgrades cost no gold", line):
        tc.append((("at", ("blacksmith",)), ("Gold",), {"dark": 0.0}, 1.0))
    elif re.search(r"Melee attack upgrades free", line):
        tc.append((("keys", ("forging", "iron_casting", "blast_furnace")), None, {"dark": 0.0}, 1.0))
    elif m := re.search(r"New Town Centers spawn (\d+) Sheep starting in Castle Age", line):
        civ.tc_sheep = int(m.group(1))
    elif m := re.search(r"^\+(\d+) population space in Imperial Age", line):
        civ.pop_by_age = {"imperial": int(m.group(1))}
    elif m := re.search(r"Skirmishers, Spearman-, and Scout Cavalry-line train and upgrade \+(\d+)% faster", line):
        civ.unit_time = tuple((c, 1 / (1 + int(m.group(1)) / 100))
                              for c in ("skirmisher", "spearman_line", "scout_cavalry_line"))
    elif re.search(r"Folwark replaces Mill", line):
        civ.folwark_share = FOLWARK_SHARE
    elif m := re.search(r"Mule Cart technology effects \+(\d+)%", line):
        civ.tech_effect_mult = {g: 1 + int(m.group(1)) / 100 for g in ("wood", "gold", "stone")}
    elif re.search(r"Start with a Mule Cart", line):
        civ.start_bld = {"lumber_camp": 1}
    elif m := re.search(r"Start with (\d+) Forage Bushes", line):
        civ.extra_res["berries"] = int(m.group(1)) * GURJARA_BUSH_FOOD
    elif m := re.search(r"Receive (.+) when advancing to the next Age", line):
        for amt, res in re.findall(r"\+(\d+) (food|wood|gold|stone)", m.group(1)):
            civ.age_up_res[RES_NAMES[res]] = float(amt)
    elif m := re.search(r"Town Centers spawn (\d+) Villagers when the next Age is reached", line):
        civ.age_up_vills = int(m.group(1))
    elif re.search(r"Receive one free Villager for each economic upgrade", line):
        civ.econ_tech_vills = 1
    elif m := re.search(r"Receive \+(\d+) gold for each technology researched", line):
        civ.tech_gold = float(m.group(1))
    elif m := re.search(r"Mills, Lumber- and Mining Camps provide \+(\d+) food and \+(\d+) stone when built", line):
        for b in ("mill", "berry_mill", "chicken_mill", "lumber_camp", "mining_camp"):
            civ.build_grant[b] = {"Food": float(m.group(1)), "Stone": float(m.group(2))}
    elif m := re.search(r"Military production buildings and Docks provide \+(\d+) food when built", line):
        for b in MILITARY_PRODUCTION:
            civ.build_grant[b] = {"Food": float(m.group(1))}
    elif m := re.search(r"Livestock animals last \+(\d+)% longer", line):
        civ.animal_food_mult["sheep"] = 1 + int(m.group(1)) / 100
    elif m := re.search(r"Hunters carry \+(\d+); hunted animals last \+(\d+)% longer", line):
        civ.hunt_carry_add = int(m.group(1))
        for a in ("boar", "deer"):
            civ.animal_food_mult[a] = 1 + int(m.group(2)) / 100
    elif re.search(r"Loom is researched instantly", line):
        civ.instant_techs = (*civ.instant_techs, "Loom")
        civ.free_names = tuple(n for n in civ.free_names if n != "Loom")
    elif re.search(r"Meat of hunted and livestock animals doesn't decay", line):
        civ.no_decay = True
    elif m := re.search(r"Farm upgrades provide \+(\d+)% additional food", line):
        civ.farm_tech_mult = 1 + int(m.group(1)) / 100
        if t := re.search(r"Town Centers built \+(\d+)% faster", line):
            civ.build_time_mult["town_center"] = 1 / (1 + int(t.group(1)) / 100)
    elif m := re.search(r"Town Centers built \+(\d+)% faster", line):
        civ.build_time_mult["town_center"] = 1 / (1 + int(m.group(1)) / 100)
    elif m := re.search(r"Villagers gather, build, and repair \+(\d+)% faster", line):
        civ.build_speed = 1 + int(m.group(1)) / 100
    elif m := re.search(r"Economic upgrades cost no wood and research \+(\d+)% faster", line):
        tc.append(("economic", ("Wood",), {"dark": 0.0}, 1 / (1 + int(m.group(1)) / 100)))
    elif m := re.search(r"Economic upgrades available one age earlier and cost -(\d+)% food", line):
        tc.append(("economic", ("Food",), {"dark": 1 - int(m.group(1)) / 100}, 1.0))
    elif m := re.search(r"^Technologies cost -([\d/]+)% in", line):
        tc.append(("all", None, _ages(line, [float(x) for x in m.group(1).split("/")]), 1.0))
    elif m := re.search(r"Blacksmith and Siege Workshop technologies cost -(\d+)% food", line):
        tc.append((("at", ("blacksmith", "siege_workshop")), ("Food",), {"dark": 1 - int(m.group(1)) / 100}, 1.0))
    elif m := re.search(r"Barracks and Siege Workshop upgrades cost -(\d+)% gold", line):
        tc.append((("at", ("barracks", "siege_workshop")), ("Gold",), {"dark": 1 - int(m.group(1)) / 100}, 1.0))
    elif m := re.search(r"^(Barracks|Stable|Monastery) technologies cost -(\d+)%", line):
        tc.append((("at", (m.group(1).lower(),)), None, {"dark": 1 - int(m.group(2)) / 100}, 1.0))
    elif m := re.search(r"Dock and University technologies cost -(\d+)%", line):
        tc.append((("at", ("university",)), None, {"dark": 1 - int(m.group(1)) / 100}, 1.0))
    elif m := re.search(r"Archery Unit technologies at the Archery Range and Blacksmith cost -(\d+)%", line):
        cut = {"dark": 1 - int(m.group(1)) / 100}
        tc.append((("at", ("archery_range",)), None, cut, 1.0))
        tc.append((("keys", ARCHER_SMITH_TECHS), None, cut, 1.0))
    elif m := re.search(r"Archery Range and Barracks upgrades cost -(\d+)% food", line):
        tc.append((("at", ("archery_range", "barracks")), ("Food",), {"dark": 1 - int(m.group(1)) / 100}, 1.0))
    elif m := re.search(r"Bloodlines and Scout Cavalry-line upgrades cost -(\d+)% food", line):
        tc.append((("keys", ("bloodlines", "up_546", "up_441", "up_1707")), ("Food",),
                   {"dark": 1 - int(m.group(1)) / 100}, 1.0))
    elif m := re.search(r"Heavy Cavalry Archer upgrade available in Castle Age and costs -(\d+)%", line):
        tc.append((("keys", ("up_474",)), None, {"dark": 1 - int(m.group(1)) / 100}, 1.0))
    elif m := re.search(r"Siege and Fortification upgrades cost -(\d+)% wood and research \+(\d+)% faster", line):
        tc.append((("at", ("siege_workshop",)), ("Wood",), {"dark": 1 - int(m.group(1)) / 100},
                   1 / (1 + int(m.group(2)) / 100)))
    else:
        return False
    civ.tech_cost = tuple(tc)
    return True
