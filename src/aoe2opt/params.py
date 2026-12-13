"""Scenario parameters, map presets and civ bonuses.

Base gather rates are the in-game values (wiki, DE: wood 0.39/s, gold 0.38, stone 0.36,
berries 0.31, livestock 0.33, hunt 0.41, farm 0.32). Effective rates are derived from carry
capacity and the walking distance to the drop-off: eff = fill / (fill + round trip + drop).
Distances are per-map assumptions (tiles) - tune them in MapPreset.dist.
"""
from __future__ import annotations

from dataclasses import dataclass, field

VILLAGER_SPEED = 0.8  # tiles/s
DROP_OFF_S = 1.0

# source -> (resource, base rate/s, carry capacity, building required nearby, tech-group, extra s/trip)
RAW_SOURCES = {
    "sheep": ("Food", 0.33, 10, None, "sheep", 0.0),
    "berries": ("Food", 0.31, 10, "berry_mill", "berries", 0.0),
    "boar": ("Food", 0.41, 35, None, "hunt", 0.0),  # carry 35 for huntables (wiki, Villager page)
    "deer": ("Food", 0.41, 35, None, "hunt", 0.0),  # same hunt rate/carry; scout-pushed under the Town Center
    "chicken": ("Food", 0.28, 35, None, "chicken", 0.0),  # calibrated to the r/aoe2 chicken tables
    "farm": ("Food", 0.32, 10, "mill", "farm", 2.0),  # +2s: reseeding
    "wood_tc": ("Wood", 0.39, 10, None, "wood", 0.0),
    "wood": ("Wood", 0.39, 10, "lumber_camp", "wood", 0.0),
    "gold": ("Gold", 0.38, 10, "mining_camp", "gold", 0.0),
    "stone": ("Stone", 0.36, 10, "mining_camp", "stone", 0.0),
}
DEFAULT_DIST = {"sheep": 0.0, "berries": 1.0, "boar": 0.0, "deer": 0.0, "chicken": 1.0, "farm": 1.5,
                "wood_tc": 2.5, "wood": 1.0, "gold": 1.0, "stone": 1.0}


def gather_eff(source: str, dist: float, cap_mult: float = 1.0, speed_mult: float = 1.0,
               extra_cap: float = 0.0) -> float:
    _, rate, cap, _, _, extra = RAW_SOURCES[source]
    fill = (cap + extra_cap) * cap_mult / rate
    return fill / (fill + 2 * dist / (VILLAGER_SPEED * speed_mult) + DROP_OFF_S + extra)


# (carry capacity multiplier, walk speed multiplier) after: nothing / Wheelbarrow / Hand Cart.
# Wheelbarrow +25% carry & +10% speed, Hand Cart +50% carry & +10% speed on top (wiki: capacity
# 10 -> 13 -> 20), so the cumulative values are ~1.3x / 2.0x carry and 1.1x / 1.21x speed.
CARRY_STAGES = [(1.0, 1.0), (1.3, 1.1), (2.0, 1.21)]

# source -> (resource, rate/s, default efficiency, building required nearby, tech-group)
SOURCES = {s: (v[0], v[1], gather_eff(s, DEFAULT_DIST[s]), v[3], v[4]) for s, v in RAW_SOURCES.items()}

# tech key -> (tech-group -> additive gather-rate bonus). Source: aoe2db.com/farming-rates.
# Farm techs do NOT change gather rate in DE: they add food to farms (FARM_TECH_FOOD).
TECH_BONUS = {
    "double_bit_axe": {"wood": 0.20}, "bow_saw": {"wood": 0.20}, "two_man_saw": {"wood": 0.10},
    "gold_mining": {"gold": 0.15}, "gold_shaft_mining": {"gold": 0.15},
    "stone_mining": {"stone": 0.15}, "stone_shaft_mining": {"stone": 0.15},
}
FARM_TECH_FOOD = {"horse_collar": 75.0, "heavy_plow": 125.0, "crop_rotation": 175.0}
# Khitans: Pastures replace Farms. A Pasture holds 3 animals x 115 food and is worked by 2 herders; each Mill tech
# adds animals to Pastures built afterwards (345 -> 460 -> 690 -> 1035 food). Herders work ~3% faster than farmers.
# Source: civ notes after the Dec 2025 / Feb 2026 patches (note.com/uorijemat, "Civilization Notes (13) Khitans").
PASTURE_FOOD = 345.0
PASTURE_TECH_FOOD = {"domestication": 115.0, "pastoralism": 230.0, "transhumance": 345.0}
PASTURE_VILLAGERS = 2
PASTURE_RATE_MULT = 1.027  # +7% after update 147949, then herders -4% in update 169123 (Feb 2026)
# Techs the economy model cares about (the search may research them even if not a target).
ECON_TECHS = list(TECH_BONUS) + list(FARM_TECH_FOOD) + list(PASTURE_TECH_FOOD) + ["wheelbarrow", "hand_cart"]
# "Economic upgrades" for civ bonuses (Vietnamese, Burgundians, Wei): the carry techs and the Mill, Lumber Camp and
# Mining Camp techs.
ECONOMIC_UPGRADES = frozenset(ECON_TECHS)

FARM_FOOD = 175.0
VILLAGERS_PER_FARM = 1
BOAR_FOOD = 340.0  # food per wild boar (wiki)
BOAR_ROT = 0.4  # food/s each lured boar loses to decay (wiki: aggressive huntables)
CARCASS_ROT = 0.25  # food/s decay for non-boar carcasses (sheep, deer) once killed
SHEEP_FOOD = 100.0
DEER_FOOD = 140.0  # food per deer (wiki Deer page)
CHICKEN_FOOD = 75.0  # food per wild chicken (wiki, current patch)
CHICKEN_ROT = 0.125  # food/s decay once killed (wiki: half the deer rate)
CHICKEN_TC_DIST = 8.0  # tiles to the Town Center: a ~10 s walk each way at 0.8 tiles/s (user, r/aoe2 1jyvkae)
CHICKEN_MILL = "chicken_mill"  # separate Mill beside the chickens: the only drop-off for chickens
BERRY_MILL = "berry_mill"  # separate Mill at the berries: the only drop-off for berries
CHICKEN_MILL_DIST = 2.0  # tiles from a chicken to that Mill: the chickens are a little spread out (user)
FARMS_PER_DROPOFF = 8  # farms each Town Center or Mill supports (user)
CHICKEN_GATHER_CAP = 2  # villagers per chicken: two villagers empty one in a single trip (wiki)
DEER_FIRST_S = 180.0  # ASSUMPTION (user): the scout finds sheep first, so the first deer arrives at ~3:00 ...
DEER_GAP_S = 60.0  # ... and another one roughly every minute after that (user)
LURE_S = 30.0  # ASSUMPTION: seconds a villager is away luring one boar to the Town Center
FIRST_LURE_S = 60.0  # ASSUMPTION (user): boars are not scouted until about a minute in, except on Black Forest
SWITCH_WALK_S = 10.0  # walk penalty when a villager is moved between resources
# Player-facing names for resource tasks (anything not listed is its key with underscores as spaces)
SOURCE_LABELS = {"wood_tc": "straggler trees", "wood": "woodline"}


def source_label(src: str) -> str:
    """Display name of a resource task; handles a move written as 'a->b'."""
    if "->" in str(src):
        a, b = str(src).split("->")
        return f"{source_label(a)} → {source_label(b)}"
    return SOURCE_LABELS.get(src, str(src).replace("_", " "))
# ASSUMPTION (user): villagers trained at an extra Town Center start closer to their work, so the initial walk is halved
SECONDARY_TC_WALK_MULT = 0.5
BUILD_WALK_S = 10.0  # ASSUMPTION (user): walk to the site of a building (e.g. the woodline for a lumber camp)
BUILDER_FACTOR_NOTE = "n builders take base_time * 3 / (n + 2)"  # user-supplied (wiki) formula


def builder_time(base: float, n: int) -> float:
    """Construction time with n villagers building: 3t / (n + 2), so one builder takes t."""
    return base * 3.0 / (max(1, n) + 2.0)


# builder counts the beam tries per building; anything else is built by one villager
BUILDER_OPTIONS = {"town_center": (1, 3, 6), "castle": (5, 10, 15)}
BUILD_WALK_EXEMPT = frozenset({"house", "farm"})  # built anywhere / next to the Mill; builders return with no walk-back
BERRY_MAX_VILLS = 10  # max villagers gathering berries at once


@dataclass
class MapPreset:
    name: str
    caps: dict  # source -> total resource available (None = unlimited)
    walk_s: dict  # source -> seconds lost when a villager (re)starts on it
    build_walk_s: float = BUILD_WALK_S  # walk to the build site; houses are exempt (BUILD_WALK_EXEMPT)
    dist: dict = field(default_factory=lambda: dict(DEFAULT_DIST))  # tiles to drop-off
    # source -> (building, tiles): once that building exists the source drops off there at the shorter distance
    near_dropoff: dict = field(default_factory=dict)
    first_lure_s: float = FIRST_LURE_S  # earliest time a boar can be lured (it must be scouted first)


DEFAULT_MAP = "Arabia (deer)"


MAPS = {
    "Arabia (deer)": MapPreset(
        "Arabia (deer)",
        # Sources (docs/research/constants.md): 8 sheep x100, 2 boars x340, 6 berry bushes x125,
        # 4 deer x140, straggler trees ~5 x125 wood. Sheep/boar/deer sit under the Town Center.
        caps={"sheep": 800, "berries": 750, "boar": 680, "deer": 560, "wood_tc": 625,
              "farm": None, "wood": None, "gold": None, "stone": None},
        walk_s={"sheep": 1, "berries": 8, "boar": 1, "deer": 1, "farm": 5, "wood_tc": 3,
                "wood": 12, "gold": 12, "stone": 12}),
    "Arabia (chickens)": MapPreset(
        "Arabia (chickens)",
        # Same as above but the small game is 6-8 wild chickens x75 (7 used) instead of deer (wiki, Arabia).
        # The chickens are far from the Town Center: ~10 s walk each way (user, r/aoe2 1jyvkae) = 8 tiles.
        caps={"sheep": 800, "berries": 750, "boar": 680, "chicken": 525, "wood_tc": 625,
              "farm": None, "wood": None, "gold": None, "stone": None},
        walk_s={"sheep": 1, "berries": 8, "boar": 1, "chicken": 10, "farm": 5, "wood_tc": 3,
                "wood": 12, "gold": 12, "stone": 12},
        dist={**DEFAULT_DIST, "chicken": CHICKEN_TC_DIST},
        # Optional: once a chicken Mill is built the chickens drop off there instead of at the Town Center.
        near_dropoff={"chicken": (CHICKEN_MILL, CHICKEN_MILL_DIST)}),
    "Black Forest": MapPreset(
        "Black Forest",
        # Wiki (Black Forest): each player has 8 sheep, 6 berry bushes, 2 boars, 4 deer, mines. Stragglers (the few
        # trees by the Town Center) are as on Arabia on every map (user). The forest woodline is unlimited but a
        # bit further away. ASSUMPTIONS: boars are visible from the start (first_lure_s = 0), deer are scout-pushed
        # like Arabia, and berries, mines and the woodline are ~12 tiles away (a 15 s walk, user).
        caps={"sheep": 800, "berries": 750, "boar": 680, "deer": 560, "wood_tc": 625,
              "farm": None, "wood": None, "gold": None, "stone": None},
        walk_s={"sheep": 8, "berries": 15, "boar": 1, "deer": 1, "farm": 5, "wood_tc": 3,
                "wood": 15, "gold": 15, "stone": 15},
        first_lure_s=0.0),
    "Arena": MapPreset(
        "Arena",
        caps={"sheep": 0, "berries": 1000,         "boar": 340, "deer": 420, "wood_tc": 400,
              "farm": None, "wood": None, "gold": None, "stone": None},
        walk_s={"sheep": 3, "berries": 6, "boar": 8, "deer": 1, "farm": 5, "wood_tc": 6,
                "wood": 10, "gold": 8, "stone": 8}),
}


@dataclass
class Civ:
    name: str
    start_res_add: dict = field(default_factory=dict)
    extra_start_vills: int = 0
    gather_mult: dict = field(default_factory=dict)  # source -> multiplier
    cost_mult: dict = field(default_factory=dict)  # item key -> {resource: mult}
    cost_flat: dict = field(default_factory=dict)  # item key -> {resource: delta}
    free_names: tuple = ()  # tech names (or aliases) that cost nothing
    free_items: tuple = ()
    auto_techs: dict = field(default_factory=dict)  # tech key -> age item that grants it for free
    no_age_buildings: bool = False  # Khmer: no buildings needed to advance
    farm_no_mill: bool = False  # Khmer: farms need no Mill
    no_houses: bool = False  # Huns: population is not limited by houses
    tc_pop_extra: int = 0  # Chinese: each Town Center provides extra population space
    house_pop_extra: int = 0  # Incas: houses provide extra population space
    build_speed: float = 1.0  # Spanish: builders work faster
    resource_mult: float = 1.0  # Mayans: resources last longer
    carry_add: int = 0  # villager carry capacity bonus (Aztecs)
    tc_speed: dict = field(default_factory=dict)  # age key -> Town Center work-rate multiplier (Persians)
    mil_speed: float = 1.0  # military unit production speed (Aztecs)
    villager_cost_by_age: dict = field(default_factory=dict)  # age key -> villager cost multiplier
    age_cost_mult: dict = field(default_factory=dict)  # age key or 'all' -> {resource: multiplier}
    age_time_mult: float = 1.0
    train_time_mult: dict = field(default_factory=dict)  # item key -> mult
    # unit cost bonuses: (category, resources or None for all, {age: multiplier from that age on})
    unit_cost: tuple = ()
    # tech cost/time bonuses: (selector, resources or None for all, {age: multiplier from that age on}, time multiplier)
    # selector: "all", "economic", ("at", buildings), ("keys", item keys)
    tech_cost: tuple = ()
    instant_techs: tuple = ()  # tech names researched instantly (Goths: Loom)
    age_up_res: dict = field(default_factory=dict)  # resources received on reaching each new Age (Ethiopians, ...)
    age_up_vills: int = 0  # villagers each Town Center spawns on reaching each new Age (Bengalis)
    econ_tech_vills: int = 0  # free villagers per economic upgrade researched (Wei)
    tech_gold: float = 0.0  # gold received per technology researched (Spanish)
    build_grant: dict = field(default_factory=dict)  # building key -> resources received when it is built
    animal_food_mult: dict = field(default_factory=dict)  # source -> food per animal multiplier (Tatars, Goths)
    hunt_carry_add: int = 0  # extra carry capacity for hunters (Goths)
    no_decay: bool = False  # Jurchens: meat does not decay
    farm_tech_mult: float = 1.0  # Sicilians: farm upgrades give more food
    build_time_mult: dict = field(default_factory=dict)  # building key -> construction time multiplier
    villager_speed: dict = field(default_factory=dict)  # age key -> villager walk speed multiplier (Berbers)
    extra_res: dict = field(default_factory=dict)  # source -> extra food/resource available (Gurjaras forage)
    byproduct: dict = field(default_factory=dict)  # source -> (resource, amount per unit gathered)
    folwark_share: float = 0.0  # Poles: share of each new farm's food (and farm-upgrade food) received at once
    tech_effect_mult: dict = field(default_factory=dict)  # tech group -> multiplier on gather-tech effects (Armenians)
    start_bld: dict = field(default_factory=dict)  # buildings owned at the start (Georgians: a Mule Cart)
    unit_time: tuple = ()  # (unit category, train/upgrade time multiplier) (Khitans)
    tc_sheep: int = 0  # sheep each new Town Center spawns from Castle Age on (Tatars)
    pop_by_age: dict = field(default_factory=dict)  # age key -> extra population space from that age (Goths)
    unmodelled: tuple = ()  # economy-relevant bonus lines the model cannot express


# Hand-set overrides applied on top of the researched data (src/aoe2opt/data/civ_bonuses.json).
# Vikings: Wheelbarrow / Hand Cart are researched automatically on reaching Feudal / Castle.
OVERRIDES = {
    "Vikings": dict(auto_techs={"wheelbarrow": "age_feudal", "hand_cart": "age_castle"}, free_names=()),
}
_CIV_CACHE: dict[str, Civ] = {}


def civ_bonus(name: str) -> Civ:
    if name not in _CIV_CACHE:
        from dataclasses import replace

        from .civbonus import load_civ
        civ = load_civ(name)
        if name in OVERRIDES:
            civ = replace(civ, **OVERRIDES[name])
        _CIV_CACHE[name] = civ
    return _CIV_CACHE[name]


@dataclass
class Limits:
    """Caps and search-shaping numbers the simulator applies. Each is marked as a game rule or a tractability
    cap/heuristic, so it is clear what can be changed without contradicting the game."""

    max_villagers: int = 150  # most villagers a target may ask for in total (the game's pop cap is 200)
    max_farms: int = 80  # tractability cap
    max_houses: int = 40  # tractability cap (ignored for civs that need no houses)
    max_lumber_camps: int = 10  # tractability cap
    max_mining_camps: int = 10  # tractability cap
    max_town_centers: int = 5  # total including the starting one (pocket booms); a Town Center target is a total too
    max_production_buildings: int = 8  # tractability: copies of a building that produces a target unit
    default_building_limit: int = 1  # tractability: copies of any other building
    house_lookahead_pop: int = 5  # heuristic: only offer a house when pop is within this of the cap

    @property
    def max_farm_mills(self) -> int:
        """Plain Mills needed to serve `max_farms` farms (8 per drop-off, game rule), rounded up."""
        return -(-self.max_farms // FARMS_PER_DROPOFF)


@dataclass
class Scenario:
    civ: str = "Vikings"
    map_name: str = DEFAULT_MAP
    start_vills: int = 3
    start_res: dict = field(default_factory=lambda: {"Food": 200, "Wood": 200, "Gold": 100, "Stone": 200})
    horizon_s: int = 900
    dt: int = 5
    time_limit_s: int = 120
    gap: float = 0.01
    initial_assignment_free: bool = False
    no_idle_tc: bool = True  # the Town Center may not sit idle between queued items
    target: dict = field(default_factory=dict)  # item key -> count
    limits: Limits = field(default_factory=Limits)
