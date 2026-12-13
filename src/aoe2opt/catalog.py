"""Item catalogue generated from the SiegeEngineers aoe2techtree data.

Two files are used:
  aoe2opt/data/data.json          costs, build/train/research times (shared by all civs)
  aoe2opt/data/trees/<CIV>.json  per-civ tech tree: which units/techs/buildings the civ has, the
                            building that produces each one, the age it unlocks in and what it
                            upgrades from. This is the authoritative source for availability.

Naval units/buildings and defensive structures are excluded (the economy model has no fish or
fights). Prerequisites the data files do not contain are curated in BUILDING_REQS and
AGE_ADVANCE_REQ - verify those against docs/research/building_prereqs.md.
"""
from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "data.json"
TREE_DIR = DATA_DIR / "trees"
DATA_URL = "https://raw.githubusercontent.com/SiegeEngineers/aoe2techtree/master/data/data.json"
TREE_URL = "https://raw.githubusercontent.com/SiegeEngineers/aoe2techtree/master/data/trees/{name}.json"
RES = ("Food", "Wood", "Gold", "Stone")

AGES = [("feudal", "Feudal Age", 101, 1), ("castle", "Castle Age", 102, 2),
        ("imperial", "Imperial Age", 103, 3)]
# Age-up building requirements: a list of alternatives, each (building keys, number needed).
# Docks are not modelled. Civ exceptions (e.g. Khmer need none) are applied in the simulator.
AGE_ADVANCE_REQ = {
    "feudal": [(("mill", "lumber_camp", "mining_camp", "barracks"), 2)],
    "castle": [(("archery_range", "stable", "blacksmith", "market"), 2)],
    "imperial": [(("monastery", "university", "siege_workshop"), 2), (("castle",), 1)],
}
# Building prerequisites that the tree files do not carry (key -> building keys needed first).
# Source: docs/research/building_prereqs.md (fandom + ageofempires.com).
BUILDING_REQS = {
    "farm": ["mill"], "market": ["mill"], "siege_workshop": ["blacksmith"],
    "archery_range": ["barracks"], "stable": ["barracks"],
}

# Keys kept stable for items the rest of the code refers to by name. Everything else gets a
# slug of its in-game name.
BUILDING_KEYS = {70: "house", 68: "mill", 1734: "mill", 1806: "monastery", 562: "lumber_camp",
                 584: "mining_camp", 50: "farm", 12: "barracks", 87: "archery_range", 101: "stable",
                 103: "blacksmith", 84: "market", 49: "siege_workshop", 104: "monastery",
                 209: "university", 82: "castle", 621: "town_center", 109: "town_center"}
UNIT_KEYS = {83: "villager", 74: "militia", 75: "man_at_arms", 77: "long_swordsman",
             473: "two_handed", 567: "champion", 93: "spearman", 358: "pikeman", 359: "halberdier",
             4: "archer", 24: "crossbow", 492: "arbalest", 7: "skirmisher", 6: "elite_skirmisher",
             448: "scout", 546: "light_cav", 441: "hussar", 38: "knight", 283: "cavalier",
             569: "paladin", 1258: "battering_ram", 422: "capped_ram", 548: "siege_ram",
             280: "mangonel", 550: "onager", 588: "siege_onager", 279: "scorpion",
             542: "heavy_scorpion", 125: "monk", 2703: "varangian_guard",
             2704: "elite_varangian_guard", 692: "berserk", 694: "elite_berserk"}
TECH_KEYS = {22: "loom", 213: "wheelbarrow", 249: "hand_cart", 202: "double_bit_axe", 203: "bow_saw",
             221: "two_man_saw", 14: "horse_collar", 13: "heavy_plow", 12: "crop_rotation",
             55: "gold_mining", 182: "gold_shaft_mining", 278: "stone_mining",
             279: "stone_shaft_mining", 67: "forging", 68: "iron_casting", 75: "blast_furnace",
             74: "scale_mail", 76: "chain_mail", 77: "plate_mail", 199: "fletching",
             200: "bodkin_arrow", 201: "bracer", 211: "padded_archer", 212: "leather_archer",
             219: "ring_archer", 435: "bloodlines", 93: "ballistics", 377: "siege_engineers",
             463: "chieftains", 49: "bogsveigar"}

DOCK, EXCLUDED_BUILDINGS = 45, {45, 598, 72, 792, 487, 117, 155, 276, 79, 234, 235, 236}
UNIT_LINK_TYPES = {"Unit", "UnitUpgrade", "UniqueUnit", "RegionalUnit"}
POP_ROOM = {"house": 5, "town_center": 5}
# Regional drop-off buildings that replace standard ones. Each is modelled as one copy per role it fills, so a civ
# still needs one at each resource site, like the Mill / Lumber Camp / Mining Camp it replaces.
#   Settlement (Incas, Tupi, Mapuche, Muisca): replaces all three, +5 population, counts as two buildings for Feudal Age
#   Mule Cart (Armenians, Georgians): a mobile drop-off replacing the Lumber Camp and Mining Camp
SETTLEMENT, MULE_CART = 2556, 1808
REGIONAL_DROPOFF = {
    SETTLEMENT: [("mill", "Settlement (farms)"), ("lumber_camp", "Settlement (wood)"),
                 ("mining_camp", "Settlement (mines)")],
    MULE_CART: [("lumber_camp", "Mule Cart (wood)"), ("mining_camp", "Mule Cart (mines)")],
}
ROLE_TECHS = {"lumber_camp": {202, 203, 221}, "mining_camp": {55, 182, 278, 279}}  # techs moved to the right copy


@dataclass
class Item:
    key: str
    name: str
    kind: str  # unit | building | tech | age
    cost: dict
    time: float
    at: str | None  # building key that produces/researches it (None for buildings)
    age: int  # minimum age index (0 dark .. 3 imperial)
    reqs: list = field(default_factory=list)  # item keys that must be completed
    data_id: int = 0
    pop: int = 0
    produces_pop_room: int = 0
    base: str | None = None  # for upgraded unit tiers: the base unit that is actually trained
    unit_id: int | None = None  # for unit-upgrade techs: the unit they upgrade to (icon fallback)
    age_weight: int = 1  # how many buildings this counts as for an Age requirement (a Settlement counts as two)


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def load_raw() -> dict:
    if not DATA_FILE.exists():
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(DATA_URL, DATA_FILE)
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def load_tree(civ: str) -> dict:
    name = re.sub(r"[^A-Z0-9]", "", civ.upper())
    f = TREE_DIR / f"{name}.json"
    if not f.exists():
        TREE_DIR.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(TREE_URL.format(name=name), f)
    with open(f, encoding="utf-8") as fh:
        return json.load(fh)


def _cost(rec) -> dict:
    return {r: float(rec.get("Cost", {}).get(r, 0)) for r in RES}


def _available(node) -> bool:
    """The tree files list every generic node for every civ; ones the civ lacks are marked NotAvailable."""
    return node.get("node_status") != "NotAvailable"


def build_catalog(civ_name: str = "Vikings") -> dict[str, Item]:
    raw, tree = load_raw(), load_tree(civ_name)
    d = raw["data"]
    items: dict[str, Item] = {}
    used: set[str] = set()

    def new_key(preferred: str | None, name: str, suffix: str) -> str:
        key = preferred or slug(name)
        if key in used:
            key = f"{key}_{suffix}"
        used.add(key)
        return key

    # ---- buildings
    bkey: dict[int, str] = {}
    buildings = [b for b in tree["buildings"] if _available(b)]
    have = {b["node_id"] for b in buildings}
    for b in buildings:
        nid = b["node_id"]
        if nid in EXCLUDED_BUILDINGS or nid == 109:
            continue
        if nid == 1734 and 68 in have:  # Folwark replaces the Mill
            continue
        if nid in REGIONAL_DROPOFF:
            continue  # added below, one copy per role
        data_id = 621 if nid == 621 else nid
        rec = d["Building"].get(str(data_id))
        if rec is None:
            continue
        key = BUILDING_KEYS.get(nid) or new_key(None, b["name"], str(nid))
        used.add(key)
        bkey[nid] = key
        up = b.get("building_upgraded_from_id")
        reqs = list(BUILDING_REQS.get(key, []))
        if up in bkey and bkey[up] not in reqs:
            reqs.append(bkey[up])
        items[key] = Item(key, b["name"], "building", _cost(rec), float(rec["TrainTime"]), None,
                          b["age_id"] - 1, reqs, nid, produces_pop_room=POP_ROOM.get(key, 0))
    for nid, roles in REGIONAL_DROPOFF.items():
        b = next((x for x in buildings if x["node_id"] == nid), None)
        rec = d["Building"].get(str(nid))
        if b is None or rec is None:
            continue
        for key, label in roles:
            if key in items:
                continue
            used.add(key)
            items[key] = Item(key, label, "building", _cost(rec), float(rec["TrainTime"]), None, b["age_id"] - 1,
                              list(BUILDING_REQS.get(key, [])), nid,
                              produces_pop_room=5 if nid == SETTLEMENT else 0,
                              age_weight=2 if nid == SETTLEMENT else 1)
        bkey[nid] = roles[0][0]
    bkey[109] = "town_center"
    bkey.setdefault(621, "town_center")
    if "town_center" not in items:  # a civ without a buildable TC still has the starting one
        rec = d["Building"]["109"]
        items["town_center"] = Item("town_center", "Town Center", "building", _cost(rec),
                                    float(rec["TrainTime"]), None, 3, [], 109, produces_pop_room=5)
    used.add("town_center")

    def at_key(node) -> str | None:
        return bkey.get(node["building_id"])

    # ---- units (lines: untrained tiers are an upgrade tech + the base unit)
    unit_nodes = {n["node_id"]: n for n in tree["units_techs"]
                  if n["use_type"] == "Unit" and n["building_id"] != DOCK and _available(n)}

    def linked(n):
        """The unit node this one upgrades from (the tree reuses link_id for building nodes too)."""
        lid = n["link_id"]
        return lid if lid is not None and n["link_node_type"] in UNIT_LINK_TYPES else None

    def base_of(node):
        seen = set()
        while linked(node) in unit_nodes and node["node_id"] not in seen:
            seen.add(node["node_id"])
            node = unit_nodes[linked(node)]
        return node

    ukey: dict[int, str] = {}
    for uid, n in unit_nodes.items():
        if str(uid) not in d["Unit"] or at_key(n) is None:
            continue
        ukey[uid] = new_key(UNIT_KEYS.get(uid), n["name"], str(uid))
    for uid, key in ukey.items():
        n, rec = unit_nodes[uid], d["Unit"][str(uid)]
        age = n["age_id"] - 1
        is_tier = linked(n) in ukey
        up_rec = d["unit_upgrades"].get(str(uid)) if is_tier else None
        if is_tier and up_rec is None:
            used.discard(key)  # no upgrade tech in the data: not obtainable
            continue
        if not is_tier:
            items[key] = Item(key, n["name"], "unit", _cost(rec), float(rec["TrainTime"]), at_key(n),
                              age, [], uid, pop=1)
            continue
        up_key = f"up_{uid}"
        prev = unit_nodes[linked(n)]
        prev_up = f"up_{prev['node_id']}" if linked(prev) in ukey else None
        items[up_key] = Item(up_key, f"Upgrade: {n['name']}", "tech", _cost(up_rec),
                             float(up_rec["ResearchTime"]), at_key(n), age,
                             [prev_up] if prev_up else [], up_rec["ID"], unit_id=uid)
        base = ukey.get(base_of(n)["node_id"])
        items[key] = Item(key, n["name"], "unit", _cost(rec), float(rec["TrainTime"]), at_key(n), age,
                          [up_key], uid, pop=1, base=base)

    # ---- techs
    tkey: dict[int, str] = {}
    tech_nodes = [n for n in tree["units_techs"] if n["use_type"] == "Tech" and n["building_id"] != DOCK
                  and n["node_id"] not in (101, 102, 103) and _available(n)]
    for n in tech_nodes:
        tid = n["node_id"]
        if str(tid) not in d["Tech"] or at_key(n) is None:
            continue
        tkey[tid] = new_key(TECH_KEYS.get(tid), n["name"], str(tid))
    for n in tech_nodes:
        tid = n["node_id"]
        if tid not in tkey:
            continue
        rec = d["Tech"][str(tid)]
        link = n["link_id"] if n["link_node_type"] == "Research" else None
        reqs = [tkey[link]] if link in tkey else []
        at = at_key(n)
        if n["building_id"] in REGIONAL_DROPOFF:  # research it at the copy in the matching role
            at = next((role for role, ids in ROLE_TECHS.items() if tid in ids), at)
        items[tkey[tid]] = Item(tkey[tid], n["name"], "tech", _cost(rec), float(rec["ResearchTime"]),
                                at, n["age_id"] - 1, reqs, tid)

    # ---- ages
    prev = None
    for key, name, tid, idx in AGES:
        rec = d["Tech"][str(tid)]
        items[f"age_{key}"] = Item(f"age_{key}", name, "age", _cost(rec), float(rec["ResearchTime"]),
                                   "town_center", idx - 1, [prev] if prev else [], tid)
        prev = f"age_{key}"

    # drop items whose producer or prerequisites vanished
    changed = True
    while changed:
        changed = False
        for k, v in list(items.items()):
            if any(r not in items for r in v.reqs) or (v.at and v.at not in items) or \
                    (v.base is not None and v.base not in items):
                del items[k]
                changed = True
    return items


def civ_names() -> list[str]:
    return sorted(load_raw()["civs"].keys())


def resolve_targets(target: dict, items: dict[str, Item]) -> dict:
    """Turn 'N x tier unit' into 'N x base unit' plus the upgrade tech it needs."""
    out: dict = {}
    for k, n in target.items():
        base = items[k].base
        if base is None:
            out[k] = max(out.get(k, 0), n)
            continue
        out[base] = max(out.get(base, 0), n)
        for r in items[k].reqs:
            out[r] = 1
    return out
