"""Deterministic build-order simulator + beam search (no solver needed).

State advances event-to-event. An "action" = queue an item (waiting until it is
affordable / unlocked / its producer is free), train a villager to a given
resource, or move one villager between resources. Beam search runs over
time buckets, keeping the best `width` states per bucket.
"""
from __future__ import annotations

import bisect
import copy
import heapq
import itertools
import math
import warnings
from collections import defaultdict, deque
from dataclasses import dataclass, replace

import pandas as pd

from .catalog import AGE_ADVANCE_REQ, RES, build_catalog, load_raw, resolve_targets
from .model import AGE_ITEMS, ECON_BASE, MILL_KEYS, _apply_civ, _closure, add_map_buildings
from .params import (
    BERRY_MAX_VILLS,
    BERRY_MILL,
    BOAR_FOOD,
    BOAR_ROT,
    BUILD_WALK_EXEMPT,
    BUILDER_OPTIONS,
    CARCASS_ROT,
    CARRY_STAGES,
    CHICKEN_FOOD,
    CHICKEN_GATHER_CAP,
    CHICKEN_MILL,
    CHICKEN_ROT,
    DEER_FIRST_S,
    DEER_FOOD,
    DEER_GAP_S,
    DEFAULT_DIST,
    ECON_TECHS,
    ECONOMIC_UPGRADES,
    FARM_FOOD,
    FARM_TECH_FOOD,
    FARMS_PER_DROPOFF,
    LURE_S,
    MAPS,
    PASTURE_FOOD,
    PASTURE_RATE_MULT,
    PASTURE_TECH_FOOD,
    PASTURE_VILLAGERS,
    SECONDARY_TC_WALK_MULT,
    SHEEP_FOOD,
    SOURCES,
    SWITCH_WALK_S,
    TECH_BONUS,
    VILLAGERS_PER_FARM,
    Scenario,
    builder_time,
    civ_bonus,
    gather_eff,
    source_label,
)

EPS = 1e-7
EVENT_COLS = ["time_s", "item", "key", "count", "src", "n_vill", "train_s", "walk_s", "builders", "back_s"]
IDLE_PEN = 4.0  # objective seconds charged per second the Town Center sits idle
SPEND_PEN = 0.002  # objective seconds per resource spent (tie-breaker only)
MOVE_PEN = 0.5  # objective seconds per group of villagers moved between two tasks at once
UNREACHABLE_S = 1e4  # estimated seconds for a resource with no income and no villagers coming
GRID_S = 5.0  # time grid the simulator steps on (see Sim.advance)
RI = {r: i for i, r in enumerate(RES)}
AGE_NAMES = ("dark", "feudal", "castle", "imperial")
EV_BLD, EV_RET, EV_TECH, EV_VARR, EV_LURE, EV_DEER, EV_BACK = 0, 1, 2, 3, 4, 5, 6
# buildings put up at the resource itself: their builders start gathering there with no walk back
RESOURCE_BUILDINGS = frozenset({"town_center", "lumber_camp", "mining_camp", *MILL_KEYS})
# food per animal, rot per second per carcass (non-boar carcasses rot 0.25/s)
ANIMALS = {"sheep": (SHEEP_FOOD, CARCASS_ROT), "boar": (BOAR_FOOD, BOAR_ROT), "deer": (DEER_FOOD, CARCASS_ROT),
           "chicken": (CHICKEN_FOOD, CHICKEN_ROT)}
AUTO = "auto"  # action key of a villager the no-idle autopilot trained (its src is the resource it went to)
GATHER_CAP = {"sheep": 6, "boar": 8, "deer": 5, "chicken": CHICKEN_GATHER_CAP}  # max villagers per carcass


class State:
    __slots__ = (
        "alive",
        "bld",
        "cfood",
        "ev",
        "farm_total",
        "fin",
        "free",
        "gathered",
        "gr",
        "hist",
        "idle",
        "last_move",
        "left",
        "lures",
        "move_groups",
        "move_key",
        "own",
        "pop",
        "res",
        "rotted",
        "seq",
        "spent",
        "t",
        "techs",
        "vills",
    )

    def clone(self) -> State:
        n = State()
        n.t, n.pop, n.gathered, n.fin, n.hist = self.t, self.pop, self.gathered, self.fin, self.hist
        n.last_move, n.seq, n.idle, n.lures = self.last_move, self.seq, self.idle, self.lures
        n.spent = self.spent
        n.move_groups, n.move_key = self.move_groups, self.move_key
        n.farm_total = self.farm_total
        n.res = self.res[:]
        n.gr = self.gr[:]
        n.vills, n.bld, n.own, n.left = dict(self.vills), dict(self.bld), dict(self.own), dict(self.left)
        n.alive, n.cfood, n.rotted = dict(self.alive), dict(self.cfood), dict(self.rotted)
        n.free = {k: v[:] for k, v in self.free.items()}
        n.techs, n.ev = set(self.techs), self.ev[:]
        return n


class Sim:
    def __init__(self, sc: Scenario):
        self.sc = sc
        items = build_catalog(sc.civ)
        add_map_buildings(items, sc.map_name)
        _apply_civ(items, sc)
        for k in sc.target:
            if k not in items:
                raise ValueError(f"'{k}' is not available to {sc.civ}")
        auto = civ_bonus(sc.civ).auto_techs
        # an automatic tech is reached by its age, so a target on it becomes the age itself
        target = {}
        for k, n in sc.target.items():
            k = auto.get(k, k)
            target[k] = max(target.get(k, 0), n)
        if "villager" in target:  # the target is a total, the simulator counts villagers trained
            target["villager"] -= sc.start_vills + civ_bonus(sc.civ).extra_start_vills
            if target["villager"] <= 0:
                del target["villager"]
        if "town_center" in target:  # likewise a total: the starting Town Center is already built
            target["town_center"] -= 1
            if target["town_center"] <= 0:
                del target["town_center"]
        # Khitans: Pastures replace Farms. The Pasture takes the farm's place in the model (see the farm_* settings).
        self.pasture = "farm" not in items and "pasture" in items
        if self.pasture:
            items["farm"] = replace(items.pop("pasture"), key="farm")
            if "pasture" in target:
                target["farm"] = max(target.pop("pasture"), target.get("farm", 0))
        self._civ_item_rules(items, civ_bonus(sc.civ))
        resolved = resolve_targets(target, items)
        econ = [k for k in ECON_BASE + ECON_TECHS if k in items and k not in auto]
        self.items = {k: items[k] for k in sorted(_closure(items, list(resolved) + econ))}
        self.civ = civ_bonus(sc.civ)
        self.map = copy.deepcopy(MAPS[sc.map_name])
        for k, extra in self.civ.extra_res.items():  # e.g. Gurjaras start with extra forage bushes
            if self.map.caps.get(k) is not None:
                self.map.caps[k] += extra
        for k in ("berries", "wood_tc"):  # Mayans: resources last longer (animals: see self.animals)
            if self.map.caps.get(k):
                self.map.caps[k] *= self.civ.resource_mult
        # food per animal and decay per second, after civ bonuses
        self.animals = {src: (food * self.civ.resource_mult * self.civ.animal_food_mult.get(src, 1.0),
                              0.0 if self.civ.no_decay else rot) for src, (food, rot) in ANIMALS.items()}
        # farms (or Khitan Pastures): food per new farm, food the Mill techs add, villagers per farm
        self.farm_base = PASTURE_FOOD if self.pasture else FARM_FOOD
        self.farm_tech_food = {k: v * self.civ.farm_tech_mult
                               for k, v in (PASTURE_TECH_FOOD if self.pasture else FARM_TECH_FOOD).items()}
        self.vills_per_farm = PASTURE_VILLAGERS if self.pasture else VILLAGERS_PER_FARM
        # which building a source needs for drop-off (Khmer farmers drop off at the Town Center)
        self.src_bld = {s: v[3] for s, v in SOURCES.items()}
        if self.civ.farm_no_mill or self.pasture:  # herders drop off at the Pasture itself
            self.src_bld["farm"] = None
            if "farm" in self.items:
                self.items["farm"].reqs = [r for r in self.items["farm"].reqs if r != "mill"]
        self.no_idle = sc.no_idle_tc
        self.trace = None
        self.start_vills = sc.start_vills + civ_bonus(sc.civ).extra_start_vills
        self.n_boars = int(round(self.map.caps.get("boar", 0) / BOAR_FOOD))
        self.targets = resolved
        self.stage = self.targets
        self.needed = _closure(self.items, list(self.targets))
        max_age = max((self.items[k].age for k in self.needed), default=0)
        econ_ok = {k for k in ECON_BASE + ECON_TECHS
                   if k in self.items and self.items[k].age <= max_age}
        self.allowed = self.needed | econ_ok
        if "villager" in self.targets and "town_center" in self.items:
            # a villager boom may pay for Castle Age to build extra Town Centers, which the target alone would not allow
            self.allowed |= _closure(self.items, ["town_center"])
        self.sources = [s for s in SOURCES
                        if self.map.caps.get(s, 0) != 0 and not (self.src_bld[s] and self.src_bld[s] not in self.items)]
        # gather rate per source for each carry stage (none / Wheelbarrow / Hand Cart); a civ whose villagers walk
        # faster from Feudal Age on (Berbers) gets a second set of tables for then
        vs = self.civ.villager_speed
        self.rate_tbl, self.near_rates = self._rate_tables(vs.get("dark", 1.0))
        self.rate_tbl_late, self.near_rates_late = (self._rate_tables(vs["feudal"]) if "feudal" in vs
                                                    else (self.rate_tbl, self.near_rates))
        self.base = {s: tbl[0] for s, tbl in self.rate_tbl.items()}
        boom = ["town_center"] if "villager" in self.targets and "town_center" in self.items else []
        self.chain = [k for k in _closure(self.items, [*self.targets, *boom])
                      if k not in self.targets and k != "villager"]
        # what the target itself needs (no optional boom Town Centers): the time heuristic's remaining cost
        self.core_chain = [k for k in _closure(self.items, list(self.targets))
                           if k not in self.targets and k != "villager"]
        self.limit = {}
        lim = sc.limits
        prod_for_targets = {self.items[k].at for k in self.targets if k in self.items}
        building_limit = {
            "house": 0 if self.civ.no_houses else lim.max_houses, "farm": lim.max_farms,
            "lumber_camp": lim.max_lumber_camps, "mining_camp": lim.max_mining_camps,
            "mill": lim.max_farm_mills, BERRY_MILL: 1, CHICKEN_MILL: 1,
            "town_center": max(self.targets.get("town_center", 0), lim.max_town_centers - 1),  # extras only
        }
        for k, it in self.items.items():
            if k == "villager":
                self.limit[k] = max(lim.max_villagers, self.targets.get(k, 0))
            elif it.kind == "unit":
                self.limit[k] = self.targets.get(k, 0)
            elif it.kind == "building":
                default = lim.max_production_buildings if k in prod_for_targets else lim.default_building_limit
                self.limit[k] = building_limit.get(k, max(default, self.targets.get(k, 0)))
            else:
                self.limit[k] = 1
        # population room per building (houses, Town Centers, Settlements) after civ bonuses
        self.pop_room = {k: it.produces_pop_room + (self.civ.tc_pop_extra if k == "town_center"
                                                    else self.civ.house_pop_extra)
                         for k, it in self.items.items() if it.produces_pop_room}
        self.pop_room.setdefault("town_center", 5 + self.civ.tc_pop_extra)
        self.tmax = float(sc.horizon_s)
        self.best_fin = math.inf
        self.auto_q: deque = deque()  # sources for autopilot villagers, filled only while replaying a build order

    def _rate_tables(self, speed: float):
        """Gather rate per source and carry stage at a villager walk-speed multiplier, and the same for sources
        that drop off closer once a nearer building exists (source -> (building, rates))."""
        civ = self.civ

        def rate(s, dist, cm, sm):
            carry = civ.carry_add + (civ.hunt_carry_add if s in ("boar", "deer") else 0)
            mult = civ.gather_mult.get(s, 1.0) * (PASTURE_RATE_MULT if s == "farm" and self.pasture else 1.0)
            return SOURCES[s][1] * gather_eff(s, dist, cm, sm * speed, carry) * mult

        tbl = {s: [rate(s, self.map.dist.get(s, DEFAULT_DIST[s]), cm, sm) for cm, sm in CARRY_STAGES]
               for s in self.sources}
        near = {s: (b, [rate(s, tiles, cm, sm) for cm, sm in CARRY_STAGES])
                for s, (b, tiles) in self.map.near_dropoff.items() if s in self.sources}
        return tbl, near

    @staticmethod
    def _unit_in(cat: str, k: str, it, classes: set) -> bool:
        """Is unit `k` in a civ-bonus unit category? Categories follow the game's armour classes (1 infantry,
        8 cavalry, 15 archers, 20 siege, 23 gunpowder, 25 monks, 27 spearmen, 30 camels, 38 skirmishers)."""
        if k == "villager":
            return cat == "all"
        return {
            "all": True,
            "infantry": 1 in classes,
            "foot_archer": 15 in classes and not classes & {8, 23},
            "ranged_soldiers": 15 in classes,
            "cavalry_archer": k in ("cavalry_archer", "heavy_cavalry_archer"),
            "camel_rider": 30 in classes,
            "skirmisher": 38 in classes,
            "spearman_line": 27 in classes,
            "military": 25 not in classes and it.at not in ("town_center", "market", "monastery"),
            "scout_cavalry_line": k in ("scout", "light_cav", "hussar", "winged_hussar"),
            "siege_weapons": 20 in classes,
            "siege_workshop_units": it.at == "siege_workshop",
            "stable_units": it.at == "stable",
            "gunpowder": 23 in classes,
        }.get(cat, False)

    def _civ_item_rules(self, items, civ) -> None:
        """Bake static civ time effects into the items and collect age-dependent cost rules (self.cost_rules:
        item key -> [(resources or None for all, {age: multiplier from that age on})])."""
        units = load_raw()["data"]["Unit"]
        self.cost_rules: dict = {}
        for k, it in items.items():
            rules = []
            if it.kind == "unit":
                rec = units.get(str(it.data_id), {})
                classes = {a["Class"] for a in rec.get("Armours", [])}
                rules += [(res, ages) for cat, res, ages in civ.unit_cost if self._unit_in(cat, k, it, classes)]
                for cat, tm in civ.unit_time:
                    if self._unit_in(cat, k, it, classes):
                        it.time *= tm
                        up = items.get(f"up_{it.data_id}")  # the upgrade to this unit researches faster too
                        if up is not None:
                            up.time *= tm
            elif it.kind == "tech":
                for sel, res, ages, tmult in civ.tech_cost:
                    hit = (sel == "all" or (sel == "economic" and k in ECONOMIC_UPGRADES)
                           or (isinstance(sel, tuple) and sel[0] == "at" and it.at in sel[1])
                           or (isinstance(sel, tuple) and sel[0] == "keys" and k in sel[1]))
                    if hit:
                        rules.append((res, ages))
                        it.time *= tmult
                if it.name in civ.instant_techs:
                    it.time = 0.0
            elif it.kind == "building":
                it.time *= civ.build_time_mult.get(k, 1.0)
            if rules:
                self.cost_rules[k] = rules

    # ---- state helpers -------------------------------------------------
    def initial_states(self):
        n = self.sc.start_vills + self.civ.extra_start_vills
        free_src = [s for s in self.sources if not self.src_bld[s] and s not in ("boar", "deer")]
        return [self.make_state(c) for c in itertools.combinations_with_replacement(free_src, n)]

    def make_state(self, combo):
        sc, civ = self.sc, self.civ
        n = sc.start_vills + civ.extra_start_vills
        s = State()
        s.t, s.pop, s.gathered, s.fin, s.last_move, s.seq, s.idle = 0.0, n + 1, 0.0, 0.0, False, 0, 0.0
        s.lures = 0
        s.spent = 0.0
        s.move_groups, s.move_key = 0, None
        s.hist = (None, (0.0, "init", tuple(combo)))
        s.gr = [0.0] * 4
        s.res = [float(sc.start_res.get(r, 0) + civ.start_res_add.get(r, 0)) for r in RES]
        s.vills = {}
        for src in combo:
            s.vills[src] = s.vills.get(src, 0) + 1
        s.bld = {"town_center": 1, **civ.start_bld}
        s.free = {"town_center": [0.0], **{k: [0.0] * n for k, n in civ.start_bld.items()}}
        s.techs, s.own, s.ev = set(), {}, []
        s.left = {k: (float(v) if v is not None else math.inf) for k, v in self.map.caps.items()}
        s.left["farm"] = 0.0
        s.farm_total = 0.0
        s.left["boar"] = 0.0  # boar only becomes huntable once lured to the Town Center
        s.left["deer"] = 0.0  # deer arrive one by one (scout-pushed), see EV_DEER below
        s.alive = {"sheep": int(s.left.get("sheep", 0) // SHEEP_FOOD), "boar": 0, "deer": 0,
                   "chicken": int(s.left.get("chicken", 0) // CHICKEN_FOOD)}  # chickens are there from the start
        for a in ("sheep", "chicken"):
            if a in s.left:
                s.left[a] = s.alive[a] * self.animals[a][0]
        s.cfood = {"sheep": 0.0, "boar": 0.0, "deer": 0.0, "chicken": 0.0}
        s.rotted = {"sheep": 0.0, "boar": 0.0, "deer": 0.0, "chicken": 0.0}
        for i in range(int(round(self.map.caps.get("deer", 0) / DEER_FOOD))):
            self._push(s, DEER_FIRST_S + i * DEER_GAP_S, EV_DEER, "deer")
        return s

    def age_key(self, s) -> str:
        n = sum(a in s.techs for a in AGE_ITEMS)
        return AGE_NAMES[n]

    def cost_of(self, s, it):
        """Item cost now: civ discounts can depend on the current age (villagers, unit and tech cost bonuses)."""
        rules = self.cost_rules.get(it.key)
        if not rules and not (it.key == "villager" and self.civ.villager_cost_by_age):
            return it.cost
        age = self.age_key(s)
        cost = dict(it.cost)
        if it.key == "villager" and self.civ.villager_cost_by_age:
            m = self.civ.villager_cost_by_age.get(age, 1.0)
            cost = {r: c * m for r, c in cost.items()}
        if rules:
            cur = AGE_NAMES.index(age)
            for res, ages in rules:
                m = 1.0
                for i in range(cur + 1):
                    m = ages.get(AGE_NAMES[i], m)
                for r in (res or RES):
                    cost[r] *= m
        return cost

    def speed_at(self, s, it) -> float:
        """Work-rate multiplier for items made at the Town Center (e.g. Persians, by age)."""
        if it.at == "town_center" and self.civ.tc_speed:
            order = ("dark", "feudal", "castle", "imperial")
            cur = order.index(self.age_key(s))
            return next((self.civ.tc_speed[a] for a in reversed(order[:cur + 1]) if a in self.civ.tc_speed),
                        1.0)
        return 1.0

    def pop_cap(self, s):
        if self.civ.no_houses:
            return 200
        extra = sum(v for a, v in self.civ.pop_by_age.items() if f"age_{a}" in s.techs)
        return min(200, extra + sum(n * self.pop_room.get(k, 0) for k, n in s.bld.items()))

    def rates(self, s):
        inc = [0.0] * 4
        for src, n in s.vills.items():
            if n <= 0 or s.left.get(src, 0) <= EPS:
                continue
            res, _, _, _, grp = SOURCES[src]
            if src == "farm":
                n = min(n, self.farm_slots(s))
            elif src == "berries":
                n = min(n, BERRY_MAX_VILLS)
            elif src in ANIMALS:
                n = min(n, GATHER_CAP[src] * (s.alive[src] + math.ceil(s.cfood[src] / self.animals[src][0] - 1e-9)))
            inc[RI[res]] += n * self.vrate(s, src)
        return inc

    def farm_food(self, s):
        """Food a newly built farm (or Pasture) holds: its base plus the Mill techs researched so far."""
        tech = sum(b for t, b in self.farm_tech_food.items() if t in s.techs)
        return (self.farm_base + tech) * self.civ.resource_mult

    def live_farms(self, s) -> int:
        """Farms that still hold food. Capacity per farm is tracked (farm_total) because farms built
        before a farm tech hold less than farms built after it."""
        built = s.bld.get("farm", 0)
        if built == 0 or s.left.get("farm", 0) <= EPS:
            return 0
        avg = s.farm_total / built
        return min(built, math.ceil(s.left["farm"] / avg - 1e-9))

    def farm_slots(self, s):
        """Villager slots on farms that still hold food (an exhausted farm offers none)."""
        return self.vills_per_farm * self.live_farms(s)

    def _bonus(self, s, grp):
        bonus = 0.0
        for tk in s.techs:
            tb = TECH_BONUS.get(tk)
            if tb:
                bonus += tb.get(grp, 0)
        return 1.0 + bonus * self.civ.tech_effect_mult.get(grp, 1.0)

    def vrate(self, s, src):
        """Food/wood/... per villager-second on `src` given researched carry and gather techs."""
        stage = 2 if "hand_cart" in s.techs else 1 if "wheelbarrow" in s.techs else 0
        late = "age_feudal" in s.techs
        near = (self.near_rates_late if late else self.near_rates).get(src)
        table = near[1] if near and s.bld.get(near[0], 0) > 0 else (self.rate_tbl_late if late else self.rate_tbl)[src]
        return table[stage] * self._bonus(s, SOURCES[src][4])

    def _integrate(self, s, t2):
        dt = t2 - s.t
        if dt <= 0:
            return
        for src, n in s.vills.items():
            if src in ANIMALS or n <= 0 or s.left.get(src, 0) <= EPS:
                continue
            res = SOURCES[src][0]
            if src == "farm":
                n = min(n, self.farm_slots(s))
            elif src == "berries":
                n = min(n, BERRY_MAX_VILLS)
            amt = min(n * self.vrate(s, src) * dt, s.left[src])
            s.left[src] -= amt
            s.res[RI[res]] += amt
            s.gr[RI[res]] += amt
            s.gathered += amt
            if src in self.civ.byproduct:
                self._byproduct(s, src, amt)
        for src in ANIMALS:
            if src in self.base:
                self._animal(s, src, s.vills.get(src, 0), dt)
        s.t = t2

    def _byproduct(self, s, src, amt):
        """A second resource some civs earn while gathering (Portuguese, Shu, Varangians, Poles)."""
        r, per = self.civ.byproduct[src]
        s.res[RI[r]] += amt * per
        s.gr[RI[r]] += amt * per

    def _animal(self, s, src, n, dt):
        """Gatherers share the killed carcasses; each carcass rots on its own. A new animal is
        killed only when no carcass with food is left."""
        food, rot = self.animals[src]
        cap = GATHER_CAP[src]
        res = SOURCES[src][0]
        per_vill = self.vrate(s, src)
        remaining = dt
        for _ in range(60):
            if remaining <= EPS:
                break
            carcasses = math.ceil(s.cfood[src] / food - 1e-9) if s.cfood[src] > EPS else 0
            while n > cap * carcasses and s.alive[src] >= 1:
                s.alive[src] -= 1
                s.cfood[src] += food
                carcasses += 1
            if carcasses == 0:
                break
            rate = min(n, cap * carcasses) * per_vill
            loss = rate + rot * carcasses
            step = remaining if loss <= 0 else min(remaining, s.cfood[src] / loss)
            got = rate * step
            s.cfood[src] = max(0.0, s.cfood[src] - got - rot * carcasses * step)
            s.rotted[src] += rot * carcasses * step
            s.res[RI[res]] += got
            s.gr[RI[res]] += got
            s.gathered += got
            if src in self.civ.byproduct:
                self._byproduct(s, src, got)
            remaining -= step
        s.left[src] = s.alive[src] * food + s.cfood[src]

    def _snap(self, s):
        if self.trace is not None:
            self.trace.append((s.t, list(s.res), list(s.gr),
                               {k: v for k, v in s.vills.items() if v > 0},
                               self.start_vills + s.own.get("villager", 0)))

    def _reassign_dead(self, s):
        """Villagers on an exhausted source walk to the best alternative, like the game's auto-seek."""
        for src in [x for x in ("sheep", "chicken", "boar", "deer", "berries", "wood_tc") if x in self.base]:
            while s.vills.get(src, 0) > 0 and s.left.get(src, 0) <= 1:
                elig = [x for x in self.eligible(s) if x != src]
                if not elig:
                    break
                res = SOURCES[src][0]
                same = [x for x in elig if SOURCES[x][0] == res]
                dest = max(same, key=lambda x: self.base[x]) if same else (
                    next((x for x in self.pick_sources(s, elig) if x in elig), None))
                if dest is None:
                    break
                s.vills[src] -= 1
                self._push(s, s.t + SWITCH_WALK_S, EV_VARR, dest)

    def advance(self, s, t2):
        """Move to t2 in steps that end on a fixed time grid, so the result does not depend on how a wait was
        split into calls (villagers on an exhausted source are only re-assigned on grid points)."""
        while True:
            nxt = (math.floor(s.t / GRID_S + 1e-9) + 1) * GRID_S
            if nxt >= t2 - EPS:
                self._step(s, t2, reassign=abs(nxt - t2) <= EPS)
                return
            self._step(s, nxt, reassign=True)

    def _step(self, s, t2, reassign):
        while s.ev and s.ev[0][0] <= t2:
            t, _, kind, key = heapq.heappop(s.ev)
            self._integrate(s, t)
            if kind == EV_BLD:
                s.bld[key] = s.bld.get(key, 0) + 1
                if self.items[key].at is None:
                    s.free.setdefault(key, []).append(t)
                if key == "farm":
                    food = self.farm_food(s)
                    s.left["farm"] += food
                    s.farm_total += food
                    s.res[0] += self.civ.folwark_share * food  # Poles: the Folwark pays a share at once
                for r, amt in self.civ.build_grant.get(key, {}).items():  # e.g. Saxon camps, Wu military buildings
                    s.res[RI[r]] += amt
                if key == "town_center" and self.civ.tc_sheep and "age_castle" in s.techs:  # Tatars
                    s.alive["sheep"] += self.civ.tc_sheep
                    s.left["sheep"] = s.left.get("sheep", 0.0) + self.civ.tc_sheep * self.animals["sheep"][0]
            elif kind in (EV_RET, EV_VARR, EV_BACK):
                s.vills[key] = s.vills.get(key, 0) + 1
            elif kind == EV_LURE:
                s.alive["boar"] += 1
                s.left["boar"] += self.animals["boar"][0]
            elif kind == EV_DEER:
                s.alive["deer"] += 1
                s.left["deer"] += self.animals["deer"][0]
            else:
                if key in self.farm_tech_food and not self.pasture:
                    # existing farms get the bonus in proportion to the food they have left (update 169123,
                    # Feb 2026); a Pasture tech only adds animals to Pastures built afterwards
                    live = self.live_farms(s)
                    if live:
                        frac = min(1.0, s.left["farm"] / (live * s.farm_total / s.bld["farm"]))
                        added = live * self.farm_tech_food[key] * self.civ.resource_mult * frac
                        s.left["farm"] += added
                        s.farm_total += added
                        s.res[0] += self.civ.folwark_share * added
                s.techs.add(key)
                for tk, age in self.civ.auto_techs.items():
                    if age == key:
                        s.techs.add(tk)
                civ = self.civ
                if key in AGE_ITEMS:
                    for r, amt in civ.age_up_res.items():  # Ethiopians, Dravidians
                        s.res[RI[r]] += amt
                    if civ.age_up_vills:  # Bengalis: each Town Center spawns villagers
                        self._spawn(s, civ.age_up_vills * s.bld.get("town_center", 1))
                else:
                    if civ.tech_gold:  # Spanish
                        s.res[RI["Gold"]] += civ.tech_gold
                    if civ.econ_tech_vills and key in ECONOMIC_UPGRADES:  # Wei
                        self._spawn(s, civ.econ_tech_vills)
        self._integrate(s, t2)
        if reassign:
            self._reassign_dead(s)
        self._snap(s)

    def _spawn(self, s, n: int) -> None:
        """Free villagers appear at the Town Center and walk to the bottleneck resource (counted as trained)."""
        for _ in range(n):
            srcs = self.pick_sources(s, self.eligible(s))
            if not srcs:
                return
            src = srcs[0]
            s.pop += 1
            s.own["villager"] = s.own.get("villager", 0) + 1
            self._push(s, s.t + self.map.walk_s.get(src, 8), EV_VARR, src)

    def _push(self, s, t, kind, key):
        s.seq += 1
        heapq.heappush(s.ev, (t, s.seq, kind, key))

    def _no_build_walk(self, s, key) -> bool:
        """No walk to the site for houses and farms, or while another building of the same type is going up
        (the builders are already there)."""
        return key in BUILD_WALK_EXEMPT or any(e[2] == EV_BLD and e[3] == key for e in s.ev)

    def _pool(self, s):
        """Builders that finished a building and are walking back to their resources; they can be sent
        straight to the next building instead (no walk between buildings)."""
        back = self.map.build_walk_s
        return sorted(e for e in s.ev if e[2] == EV_BACK and e[0] - back <= s.t + EPS)

    def has_building(self, s, key) -> bool:
        """Is `key` built? Any Mill type satisfies a requirement for "mill"."""
        return any(s.bld.get(k, 0) > 0 for k in (MILL_KEYS if key == "mill" else (key,)))

    def farm_capacity(self, s, queued=False) -> int:
        """Farms the Town Centers and Mills can serve (8 each); `queued` also counts ones not yet finished."""
        if queued:  # the starting Town Center is not in s.own
            n = 1 + s.own.get("town_center", 0) + sum(s.own.get(k, 0) for k in MILL_KEYS)
        else:
            n = s.bld.get("town_center", 0) + sum(s.bld.get(k, 0) for k in MILL_KEYS)
        return FARMS_PER_DROPOFF * n

    def _prereq_ok(self, s, it):
        if it.at and s.bld.get(it.at, 0) < 1:
            return False
        if it.age > 0 and AGE_ITEMS[it.age - 1] not in s.techs:
            return False
        for r in it.reqs:
            ri = self.items[r]
            if ri.kind == "building":
                if not self.has_building(s, r):
                    return False
            elif r not in s.techs:
                return False
        if it.key == "farm" and not self.pasture and s.own.get("farm", 0) >= self.farm_capacity(s):
            return False
        if it.kind == "age" and not self.civ.no_age_buildings:
            alts = [(tuple(b for b in bset if b in self.items), need)
                    for bset, need in AGE_ADVANCE_REQ[it.key[4:]]]
            if not any(bset and sum(self.items[b].age_weight for b in bset if self.has_building(s, b)) >= need
                       for bset, need in alts):
                return False
        return True

    def _wake(self, s):
        """Earliest time >= now at which an idle Town Center could train a villager, else None."""
        if s.pop + 1 > self.pop_cap(s) or s.own.get("villager", 0) >= self.limit["villager"]:
            return None
        t = max(s.t, min(s.free["town_center"]))
        d = self.items["villager"].cost["Food"] - s.res[0]
        if d > EPS:
            rate = self.rates(s)[0]
            if rate <= EPS:
                return None
            t = max(t, s.t + d / rate)
        return t

    def _cap(self, s, it, tgt):
        """Stop waiting early when the idle Town Center should be fed a villager."""
        if self.no_idle and it.at != "town_center":
            w = self._wake(s)
            if w is not None and s.t + EPS < w < tgt:
                return w
        return tgt

    def _autopilot(self, s):
        """Train a villager on an idle Town Center. It is recorded as an "auto" action: a replay must not issue it
        as an ordinary action (that waits for it along a different arithmetic path, and the float noise flips a
        later decision), so `replay` only queues its source here and lets the autopilot fire at the same point."""
        w = self._wake(s)
        if w is not None and w <= s.t + EPS:
            elig = self.eligible(s)
            best = None
            while self.auto_q and best is None:  # a replayed build order says where this villager goes
                src = self.auto_q.popleft()
                if src in elig:
                    best = src
            if best is None:
                srcs = self.pick_sources(s, elig)
                if srcs:
                    # the bottleneck resource comes first; within it take the fastest-gathering source
                    res = SOURCES[srcs[0]][0]
                    best = max((x for x in srcs if SOURCES[x][0] == res), key=lambda x: self.base[x])
            if best is not None:
                self.issue(s, "villager", best, auto=True)

    # ---- actions ---------------------------------------------------------
    def issue(self, s, k, src=None, auto=False):
        """Mutates s; returns False if impossible before the horizon / best finish. `auto` marks a villager
        trained by the no-idle autopilot (recorded as an "auto" action)."""
        it = self.items[k]
        limit_t = min(self.tmax, self.best_fin)
        for _ in range(400):
            if s.t >= limit_t:
                return False
            if self.no_idle and it.at != "town_center":
                self._autopilot(s)
            nxt = s.ev[0][0] if s.ev else None
            blocked = not self._prereq_ok(s, it)
            if not blocked and it.pop and s.pop + 1 > self.pop_cap(s):
                blocked = True
            if not blocked and it.kind == "building" and not any(v > 0 for v in s.vills.values()) \
                    and not self._pool(s):
                blocked = True
            if blocked:
                if nxt is None:
                    return False
                self.advance(s, self._cap(s, it, nxt))
                continue
            if it.at:
                f = min(s.free[it.at])
                if f > s.t + EPS:
                    self.advance(s, self._cap(s, it, min(f, nxt) if nxt else f))
                    continue
            rate = self.rates(s)
            cost = self.cost_of(s, it)
            wait, inf = 0.0, False
            for r in RES:
                i = RI[r]
                d = cost[r] - s.res[i]
                if d > EPS:
                    if rate[i] <= EPS:
                        inf = True
                    else:
                        wait = max(wait, d / rate[i])
            if inf or wait > EPS:
                if inf and nxt is None:
                    return False
                tgt = s.t + wait if not inf else nxt
                if nxt is not None and nxt < tgt:
                    tgt = nxt
                self.advance(s, self._cap(s, it, tgt))
                continue
            break
        else:
            return False
        if s.t >= limit_t:
            return False
        if k == "villager" and src not in self.eligible(s):
            return False
        if it.at == "town_center":
            s.idle += max(0.0, s.t - min(s.free["town_center"]))
        for r in RES:
            s.res[RI[r]] -= cost[r]
        s.own[k] = s.own.get(k, 0) + 1
        s.spent += sum(cost.values())
        if it.kind == "building":
            want = max(1, int(src or 1))
            pool = self._pool(s)[:want]
            for e in pool:
                s.ev.remove(e)
            if pool:
                heapq.heapify(s.ev)
            groups = [e[3] for e in pool]
            for _ in range(min(want - len(groups), sum(s.vills.values()))):
                g = max((c, v) for v, c in s.vills.items() if c > 0)[1]
                s.vills[g] -= 1
                groups.append(g)
            n = len(groups)
            walk = 0.0 if pool or self._no_build_walk(s, k) else self.map.build_walk_s
            dur = builder_time(it.time, n) + walk
            self._push(s, s.t + dur, EV_BLD, k)
            if k in RESOURCE_BUILDINGS or k in BUILD_WALK_EXEMPT:
                for g in groups:
                    self._push(s, s.t + dur, EV_RET, g)
            else:  # the builders walk back to their resources, unless the next task is another building
                for g in groups:
                    self._push(s, s.t + dur + self.map.build_walk_s, EV_BACK, g)
        else:
            work = it.time / self.speed_at(s, it)
            fl = s.free[it.at]
            slot = fl.index(min(fl))  # slot 0 is the starting Town Center, later slots are extra ones
            fl[slot] = s.t + work
            dur = work
            if it.kind == "unit":
                s.pop += 1
                if k == "villager":
                    walk = self.map.walk_s.get(src, 8) * (SECONDARY_TC_WALK_MULT if slot > 0 else 1.0)
                    dur += walk
                    self._push(s, s.t + dur, EV_VARR, src)
            else:
                self._push(s, s.t + dur, EV_TECH, k)
        if k in self.stage:
            s.fin = max(s.fin, s.t + dur)
        s.hist = (s.hist, (s.t, AUTO if auto else k, src))
        s.last_move = False
        self._snap(s)
        return True

    def move(self, s, a, b):
        s.vills[a] -= 1
        self._push(s, s.t + SWITCH_WALK_S, EV_VARR, b)
        s.hist = (s.hist, (s.t, "move", f"{a}->{b}"))
        s.last_move = True
        key = (round(s.t, 3), a, b)
        if s.move_key != key:  # one charge per group of simultaneous moves between the same two tasks
            s.move_groups += 1
            s.move_key = key
        self._snap(s)

    def can_lure(self, s):
        return s.lures < self.n_boars and any(n > 0 for n in s.vills.values())

    def lure(self, s):
        """A villager leaves its source, lures a boar to the Town Center, then hunts it.

        Boars have to be scouted first, so on most maps the earliest lure is `first_lure_s` into the game."""
        if s.t < self.map.first_lure_s:
            self.advance(s, self.map.first_lure_s)
        src = max(((n, v) for v, n in s.vills.items() if n > 0), default=(0, None))[1]
        if src is None:
            return
        s.vills[src] -= 1
        s.lures += 1
        self._push(s, s.t + LURE_S, EV_LURE, None)
        self._push(s, s.t + LURE_S, EV_VARR, "boar")
        s.hist = (s.hist, (s.t, "lure", src))
        s.last_move = False
        self._snap(s)

    def pending(self, s, src):
        """Villagers already walking to `src` (they will take a slot on arrival)."""
        return sum(1 for e in s.ev if e[2] == EV_VARR and e[3] == src)

    def eligible(self, s):
        out = []
        arriving: dict = {}
        for e in s.ev:
            if e[2] == EV_VARR:
                arriving[e[3]] = arriving.get(e[3], 0) + 1
        for src in self.sources:
            bld = self.src_bld[src]
            if bld and not self.has_building(s, bld):
                continue
            taken = s.vills.get(src, 0) + arriving.get(src, 0)
            if src == "berries" and taken >= BERRY_MAX_VILLS:
                continue
            if src == "farm":
                if taken >= self.farm_slots(s):
                    continue
            elif s.left.get(src, 0) <= 1:
                continue
            out.append(src)
        return out

    def done(self, s):
        return all(s.own.get(k, 0) >= n for k, n in self.stage.items())

    def obj(self, s):
        """Finish time, a heavy penalty for Town Center idle seconds (when enabled), and a tiny
        spend tie-breaker so buildings/techs that don't speed anything up are not kept."""
        base = s.fin + SPEND_PEN * s.spent + MOVE_PEN * s.move_groups
        if not self.no_idle:
            return base
        return base + IDLE_PEN * (s.idle + max(0.0, s.t - min(s.free["town_center"])))

    def score(self, s):
        """Beam ranking, higher is better: minus the estimated final objective (see est_obj)."""
        return -self.est_obj(s)

    def _remaining_cost(self, s):
        """Resources still to pay for the target and the items it needs (villagers excluded)."""
        rem = [0.0] * 4
        for k in self.core_chain:
            if s.own.get(k, 0) < 1:
                for i, r in enumerate(RES):
                    rem[i] += self.items[k].cost[r]
        for k, n in self.targets.items():
            left = n - s.own.get(k, 0)
            if left > 0 and k != "villager":
                for i, r in enumerate(RES):
                    rem[i] += self.items[k].cost[r] * left
        return rem

    def _econ_time(self, s):
        """Seconds until the remaining costs are gathered. Each resource is covered by its own current income
        plus its share of the income that keeps arriving from continuous villager production (the objective
        charges for an idle Town Center, so villagers are trained throughout). Villager food, house wood and
        the wood for farms that replace the finite food are added to the shortfall."""
        inc = self.rates(s)
        n_vill = sum(v for v in s.vills.values() if v > 0)
        for e in s.ev:  # villagers walking to a task or back from building count at their destination's rate
            if e[2] in (EV_VARR, EV_RET, EV_BACK) and e[3] in self.base and s.left.get(e[3], 0) > 1:
                inc[RI[SOURCES[e[3]][0]]] += self.vrate(s, e[3])
                n_vill += 1
        rem = self._remaining_cost(s)
        vt = self.items["villager"].time / max(1, s.bld.get("town_center", 1))
        vill_left = max(0, self.limit["villager"] - s.own.get("villager", 0)) if self.no_idle else 0
        if self.targets.get("villager"):
            vill_left = max(vill_left, self.targets["villager"] - s.own.get("villager", 0))
        per_v = sum(inc) / n_vill if n_vill else 0.35
        g = per_v / vt if vill_left else 0.0  # resources/s gained per second of training
        vcost = self.items["villager"].cost["Food"]
        house = self.items.get("house")
        house_wood = 0.0 if house is None or self.civ.no_houses else house.cost["Wood"] / (5 + self.civ.house_pop_extra)
        farm = self.items.get("farm")
        pool = sum(s.left.get(x, 0.0) for x in ("sheep", "chicken", "boar", "deer", "berries") if x in self.base)
        T = 0.0
        for _ in range(2):  # the villager count depends on T: iterate once
            n_new = min(vill_left, T / vt)
            d = [max(0.0, rem[i] - s.res[i]) for i in range(4)]
            d[0] += vcost * n_new
            d[1] += house_wood * n_new
            if farm is not None:
                gap = max(0.0, d[0] - pool)
                d[1] += farm.cost["Wood"] * max(0, math.ceil(gap / self.farm_food(s)) - self.live_farms(s))
            tot = sum(d)
            if tot <= EPS:
                return 0.0
            T = 0.0
            for i in range(4):
                if d[i] <= EPS:
                    continue
                a, b = 0.5 * g * d[i] / tot, inc[i]
                if a > EPS:
                    ti = (-b + math.sqrt(b * b + 4 * a * d[i])) / (2 * a)
                elif b > EPS:
                    ti = d[i] / b
                else:
                    ti = UNREACHABLE_S
                T = max(T, ti)
        return T

    def _age_wait(self, s, age):
        """Research time of the age-ups still to click before items of `age` are available."""
        return sum(self.items[a].time for a in AGE_ITEMS[:age] if a in self.items and s.own.get(a, 0) < 1)

    def _prod_time(self, s):
        """Seconds the remaining target items need in their production buildings, ignoring resources: the
        age-ups before them, building the producer if there is none yet, then the queue split over producers."""
        queue: dict = defaultdict(float)
        start: dict = {}
        tail = UNREACHABLE_S
        for k, n in self.targets.items():
            left = n - s.own.get(k, 0)
            if left <= 0:
                continue
            it = self.items[k]
            if it.kind == "building":
                bt = builder_time(it.time, max(BUILDER_OPTIONS.get(k, (1,))))
                queue[k] = max(queue[k], bt)
                start.setdefault(k, self._age_wait(s, it.age))
                tail = min(tail, bt)
                continue
            b = it.at
            queue[b] += it.time / self.speed_at(s, it) * (left if it.kind == "unit" else 1)
            tail = min(tail, it.time)
            if b not in start:
                prod = self.items.get(b)
                age = max(it.age, prod.age if prod else 0)
                wait = self._age_wait(s, age)
                have = s.bld.get(b, 0) + s.own.get(b, 0)
                if have < 1 and prod is not None:
                    wait += prod.time + self.map.build_walk_s
                elif s.free.get(b):
                    wait = max(wait, min(s.free[b]) - s.t)
                start[b] = wait
            start[b] = max(start[b], self._age_wait(s, it.age))
        if not queue:
            return 0.0, 0.0
        best = 0.0
        for b, q in queue.items():
            # producers built or paid for (`own` counts issued buildings; the starting Town Center is not in it)
            n = max(1, s.bld.get(b, 0), s.own.get(b, 0) + (b == "town_center"))
            best = max(best, start[b] + q / n)
        return best, tail

    def est_obj(self, s):
        """Estimated final objective of the best completion of `s`: now + the larger of the economy and production
        time bounds, plus the penalties already incurred (idle Town Center, spending, villager moves)."""
        t_prod, tail = self._prod_time(s)
        t_econ = self._econ_time(s)
        fin = max(s.fin, s.t + max(t_prod, t_econ + (tail if t_econ > 0 else 0.0)))
        est = fin + SPEND_PEN * s.spent + MOVE_PEN * s.move_groups
        if self.no_idle:
            est += IDLE_PEN * (s.idle + max(0.0, s.t - min(s.free["town_center"])))
        return est

    def children(self, s):
        sc_own = s.own
        elig = self.eligible(s)
        for k, it in self.items.items():
            if k not in self.allowed or sc_own.get(k, 0) >= self.limit[k]:
                continue
            if k == "villager":
                for src in self.pick_sources(s, elig):
                    c = s.clone()
                    if self.issue(c, k, src):
                        yield c
                continue
            if not (it.at is None or s.bld.get(it.at, 0) + sc_own.get(it.at, 0) > 0):
                continue
            if it.age > 0 and AGE_ITEMS[it.age - 1] not in s.techs and sc_own.get(AGE_ITEMS[it.age - 1], 0) < 1:
                continue
            if any((self.items[r].kind == "building"
                    and sum(s.bld.get(b, 0) + sc_own.get(b, 0) for b in (MILL_KEYS if r == "mill" else (r,))) < 1)
                   or (self.items[r].kind != "building" and sc_own.get(r, 0) < 1) for r in it.reqs):
                continue
            if k == "farm" and not self.pasture and sc_own.get("farm", 0) >= self.farm_capacity(s, queued=True):
                continue
            if k == "house":
                cap = (5 + self.civ.house_pop_extra) * (sc_own.get("house", 0) + 1)
                if cap - s.pop > self.sc.limits.house_lookahead_pop:
                    continue
            wanted = k in self.targets or k in self.chain
            for n in (BUILDER_OPTIONS.get(k, (None,)) if wanted else (None,)):
                c = s.clone()
                if self.issue(c, k, n):
                    yield c
        if self.can_lure(s):
            c = s.clone()
            self.lure(c)
            yield c
        if not s.last_move:
            picks = self.pick_sources(s, elig)[:1]
            for a, n in s.vills.items():
                if n > 0 and s.left.get(a, 0) <= 1:
                    for b in picks:
                        if b != a:
                            c = s.clone()
                            self.move(c, a, b)
                            yield c

    FOOD_ORDER = ("sheep", "chicken", "boar", "deer", "berries", "farm")
    WOOD_ORDER = ("wood", "wood_tc")

    def pick_sources(self, s, elig):
        """Sources for the next villager, ranked by which resource is the bottleneck."""
        inc = self.rates(s)
        remaining = [0.0] * 4
        for k in self.chain:
            if s.own.get(k, 0) < 1:
                for i, r in enumerate(RES):
                    remaining[i] += self.items[k].cost[r]
        for k, n in self.targets.items():
            for i, r in enumerate(RES):
                remaining[i] += self.items[k].cost[r] * max(0, n - s.own.get(k, 0))
        remaining[0] += 600
        remaining[1] += 100
        # Food beyond the finite animal/berry pools has to come from farms, each costing wood.
        pool = sum(s.left.get(x, 0.0) for x in ("sheep", "chicken", "boar", "deer", "berries") if x in self.base)
        farm = self.items.get("farm")
        if farm is not None:
            gap = max(0.0, remaining[0] - s.res[0] - pool)
            food = self.farm_food(s)
            live = self.live_farms(s)
            remaining[1] += farm.cost["Wood"] * max(0, math.ceil(gap / food) - live)
        score = [(remaining[i] - s.res[i]) / (inc[i] + 0.05) for i in range(4)]
        out = []
        picked = 0
        for i in sorted(range(4), key=lambda i: -score[i]):
            if remaining[i] - s.res[i] <= 0:
                continue
            order = {0: self.FOOD_ORDER, 1: self.WOOD_ORDER, 2: ("gold",), 3: ("stone",)}[i]
            out += [src for src in order if src in elig]
            picked += 1
            if picked == 2:
                break
        return out or elig[:1]


@dataclass
class SearchResult:
    finish_s: float | None
    events: pd.DataFrame
    scenario: Scenario
    expanded: int = 0
    genome: object = None
    state: object = None
    score: float = math.inf
    idle_s: float = 0.0


def _hist_list(h):
    out = []
    while h:
        h, e = h
        out.append(e)
    return out[::-1]


def _beam_stage(sim: Sim, starts, width, bucket, final, keep=12, log=None):
    buckets: dict[int, list] = defaultdict(list)
    for s in starts:
        buckets[int(s.t // bucket)].append((sim.score(s), s))
    finals, expanded = [], 0
    sim.best_fin = math.inf
    keys = list(buckets)
    heapq.heapify(keys)
    seen_keys = set(keys)
    slack = 0.0 if final else 150.0
    while keys:
        b = heapq.heappop(keys)
        seen_keys.discard(b)
        lst = buckets.pop(b, [])
        lst.sort(key=lambda x: -x[0])
        kept, sigs = [], set()
        for sco, s in lst:
            sig = (tuple(sorted(s.own.items())), tuple(sorted((k, v) for k, v in s.vills.items() if v)),
                   int(s.t // 3), tuple(int(x // 25) for x in s.res), len(s.ev))
            if sig in sigs:
                continue
            sigs.add(sig)
            kept.append((sco, s))
            if len(kept) >= width:
                break
        for _, s in kept:
            if s.t >= sim.best_fin + slack:
                continue
            for c in sim.children(s):
                expanded += 1
                if c.t >= sim.best_fin + slack:
                    continue
                if sim.done(c):
                    metric = sim.obj(c)
                    finals.append((metric, c))
                    sim.best_fin = min(sim.best_fin, metric)
                    continue
                nb = max(b + 1, int(c.t // bucket))
                buckets[nb].append((sim.score(c), c))
                if nb not in seen_keys:
                    seen_keys.add(nb)
                    heapq.heappush(keys, nb)
        if log and kept:
            top = kept[0][1]
            log(f"bucket {b} t={b * bucket:.0f}s best={sim.best_fin} n={len(kept)} "
                f"vills={sum(top.vills.values())} own={dict(top.own)}")
    finals.sort(key=lambda x: x[0])
    return [s for _, s in finals[:keep]], finals[0][0] if finals else None, expanded


def beam_search(sc: Scenario, width: int = 60, bucket: float = 5.0, log=None,
                stage_ls_seconds: float = 0.0, cb=None, stop=None, staged: bool = True) -> SearchResult:
    """Staged beam: reach each Age in turn, then the full target (or straight to it if not staged).

    With stage_ls_seconds > 0 each stage is polished by local search; the polished state is added to the
    beam's other states (never replacing them) so the next stage keeps its alternatives. `cb(phase,
    finish_s, events, partial)` is called with each improved build order; `stop()` returning True aborts.
    """
    sim = Sim(sc)
    ages = sorted((k for k in sim.items if sim.items[k].kind == "age" and k in sim.needed),
                  key=lambda k: sim.items[k].age)
    stages = [{a: 1} for a in ages if a not in sim.targets] if staged else []
    stages.append(dict(sim.targets))
    starts, expanded = sim.initial_states(), 0
    for i, st in enumerate(stages):
        sim.stage = st
        final = i == len(stages) - 1
        label = f"Stage {i + 1}/{len(stages)}"
        if cb:
            cb(f"{label}: beam search", None, None, not final)
        starts, metric, n = _beam_stage(sim, starts, width, bucket, final, log=log)
        expanded += n
        if not starts:
            return SearchResult(None, pd.DataFrame(columns=EVENT_COLS), sc, expanded)
        if cb:
            cb(f"{label}: beam result", starts[0].fin, _events(sim, starts[0]), not final)
        if stop and stop():
            return SearchResult(None, pd.DataFrame(columns=EVENT_COLS), sc, expanded)
        if stage_ls_seconds > 0:
            r = local_search(sc, _genome(starts[0]), stage_ls_seconds, sim=sim, stop=stop,
                             cb=cb, phase=f"{label}: refining", partial=not final)
            if r is not None and r.score <= metric:
                starts, metric = [r.state] + starts, r.score
        if log:
            log(f"stage {st} done: {metric:.1f}s")
    best = starts[0]
    return SearchResult(best.fin, _events(sim, best), sc, expanded, genome=_genome(best), state=best,
                        score=metric, idle_s=best.idle)


def _events(sim: Sim, s: State) -> pd.DataFrame:
    rows = []
    vills = sim.start_vills
    ends: dict[str, list] = {}  # when each building type under construction finishes (for the walk rule)
    back = sim.map.build_walk_s
    pool: list[dict] = []  # builders of non-resource buildings walking back to their resources
    for t, k, src in _hist_list(s.hist):
        if k == "init":
            continue
        if k == AUTO:
            k = "villager"
        row = {"time_s": round(t, 1), "key": k, "count": 1, "src": src if k == "villager" else None,
               "n_vill": None, "train_s": None, "walk_s": None, "builders": None, "back_s": None}
        if k == "move":
            row["item"] = f"Move villager {source_label(src)}"
        elif k == "lure":
            row["item"] = f"Lure boar (villager from {source_label(src)})"
        else:
            it = sim.items[k]
            row["item"] = it.name + (f" -> {src}" if src and it.kind != "building" else "")
            if it.kind == "building":
                n = int(src or 1)
                row["builders"] = n
                want, reused = n, 0
                for p in sorted((p for p in pool if p["n"] > 0 and p["end"] <= t + EPS < p["end"] + back),
                                key=lambda p: p["end"]):
                    take = min(want, p["n"])
                    p["n"] -= take
                    want -= take
                    reused += take
                    if p["n"] == 0:  # everyone left for the next building: the walk back stops there
                        p["row"]["back_s"] = round(t - p["end"], 1)
                    if not want:
                        break
                no_walk = reused > 0 or k in BUILD_WALK_EXEMPT or any(e > t + EPS for e in ends.get(k, ()))
                row["walk_s"] = 0.0 if no_walk else back
                end = t + builder_time(it.time, n) + row["walk_s"]
                ends.setdefault(k, []).append(end)
                if k not in RESOURCE_BUILDINGS and k not in BUILD_WALK_EXEMPT:
                    row["back_s"] = back
                    pool.append({"end": end, "n": n, "row": row})
                if n > 1:
                    row["item"] += f" ({n} builders)"
            if k == "villager":
                vills += 1
                row.update(n_vill=vills, train_s=it.time, walk_s=sim.map.walk_s.get(src, 8))
        rows.append(row)
    df = pd.DataFrame(rows, columns=EVENT_COLS)
    df.attrs["genome"] = _genome(s)
    df.attrs["timed"] = _timed(s)
    return df


def _genome(s: State):
    h = _hist_list(s.hist)
    return h[0][2], [(k, src) for _, k, src in h[1:]]


def _timed(s: State):
    """The build order with the exact time each action was taken, for a faithful replay (see replay_timed)."""
    h = _hist_list(s.hist)
    return h[0][2], [(t, k, src) for t, k, src in h[1:]]


def replay_timed(sim: Sim, timed) -> State:
    """Re-run a build order, advancing to each action's recorded time before taking it.

    A plain replay re-derives each action's timing and can drift from the original run (the search and a
    fresh simulation do not always agree to the second), which can leave an action unreachable. Pinning the
    recorded times keeps the economy exactly as it was; an action that still cannot be taken is skipped."""
    combo, actions = timed
    s = sim.make_state(combo)
    no_idle, sim.no_idle = sim.no_idle, False  # every villager is already in the list; no auto-training on top
    try:
        for t, k, src in actions:
            if t > s.t:
                sim.advance(s, t)
            if k == AUTO:  # the autopilot is off here, so its villagers are issued like any other
                k = "villager"
            if k == "move":
                a, b = src.split("->")
                if s.vills.get(a, 0) >= 1 and b in sim.eligible(s):
                    sim.move(s, a, b)
            elif k == "lure":
                if sim.can_lure(s):
                    sim.lure(s)
            elif s.own.get(k, 0) < sim.limit.get(k, 0) and not (k == "villager" and src not in sim.sources):
                sim.issue(s, k, src)
    finally:
        sim.no_idle = no_idle
    return s


def _apply(sim: Sim, s: State, k, src) -> None:
    """Take one build-order action on `s`, or skip it if it cannot be taken now."""
    if k == AUTO:
        if sim.no_idle:  # the autopilot trains this villager at the same point; only its source is given
            sim.auto_q.append(src)
        elif s.own.get("villager", 0) < sim.limit["villager"] and src in sim.sources:
            sim.issue(s, "villager", src)
    elif k == "move":
        a, b = src.split("->")
        if s.vills.get(a, 0) >= 1 and b in sim.eligible(s):
            sim.move(s, a, b)
    elif k == "lure":
        if sim.can_lure(s):
            sim.lure(s)
    elif s.own.get(k, 0) < sim.limit.get(k, 0) and not (k == "villager" and src not in sim.sources):
        sim.issue(s, k, src)


def replay(sim: Sim, genome, require_done: bool = True):
    """Execute an action list; returns the final State, or None if the target is not reached.

    A step that cannot be taken (a prerequisite drifted, a slot filled, a source ran out) is skipped, not
    fatal. Actions after the target is reached are ignored (they could only add cost and idle time).

    An "auto" action (a villager the no-idle autopilot trained) is not issued: its source is queued for the
    autopilot, which fires again at the same point. A list the simulator produced therefore replays exactly."""
    combo, actions = genome
    s = sim.make_state(combo)
    sim.auto_q.clear()
    try:
        for k, src in actions:
            if sim.done(s):
                break
            _apply(sim, s, k, src)
    finally:
        sim.auto_q.clear()
    return s if (sim.done(s) or not require_done) else None


def timeline(sc: Scenario, genome, step: float = 5.0, timed=None) -> pd.DataFrame:
    """Per-time-step stockpile, cumulative gathered resources and villagers per source.

    Pass `timed` (events.attrs["timed"]) to replay at the recorded times, which always reproduces the run;
    otherwise the plain action list `genome` is replayed and may fail for builds that drift."""
    sim = Sim(sc)
    sim.trace = []
    s = replay_timed(sim, timed) if timed is not None else replay(sim, genome, require_done=False)
    if s is None or not sim.trace:
        return pd.DataFrame()
    snaps = sim.trace
    end = max(snaps[-1][0], s.fin)
    times = [x[0] for x in snaps]
    rows = []
    for i in range(int(end // step) + 2):
        t = i * step
        j = max(0, bisect.bisect_right(times, t) - 1)
        _, res, gr, vills, total = snaps[j]
        row = {"time_s": t, "total_vills": total}
        for ri, r in enumerate(RES):
            row[f"stock_{r}"] = res[ri]
            row[f"gathered_{r}"] = gr[ri]
        busy = 0
        for src in sim.sources:
            row[f"v_{src}"] = vills.get(src, 0)
            busy += vills.get(src, 0)
        row["v_walking_building"] = max(0, total - busy)
        rows.append(row)
    return pd.DataFrame(rows)


class _Replayer:
    """Replays candidate action lists against a reference list, resuming from a checkpoint of the reference.

    Checkpoint i is the state (and autopilot queue) before action i of the reference. A candidate that first
    differs at action p resumes from the last checkpoint at or before p, which gives exactly the state a full
    replay would. A run is abandoned once its clock passes `limit` without reaching the target: its finish, and
    so its objective, would be later than `limit`. Accepted runs therefore never touch the limit, which keeps
    their checkpoints valid when the limit later changes."""

    def __init__(self, sim: Sim, combo, every: int = 8):
        self.sim, self.combo, self.every = sim, combo, every
        self.ref: list = []
        self.ckpts: list = [(0, sim.make_state(combo), ())]

    def run(self, acts, limit: float):
        """Returns (state, actions actually used, checkpoints) or None if the target is not reached in time."""
        sim, ref = self.sim, self.ref
        p, n = 0, min(len(acts), len(ref))
        while p < n and acts[p] == ref[p]:
            p += 1
        j = len(self.ckpts) - 1
        while self.ckpts[j][0] > p:
            j -= 1
        i0, st, q = self.ckpts[j]
        s = st.clone()
        ckpts = self.ckpts[:j + 1]
        sim.auto_q.clear()
        sim.auto_q.extend(q)
        sim.best_fin = limit
        end = len(acts)
        try:
            for i in range(i0, len(acts)):
                if i > i0 and i % self.every == 0:
                    ckpts.append((i, s.clone(), tuple(sim.auto_q)))
                if sim.done(s):
                    end = i
                    break
                if s.t >= limit:
                    return None
                k, src = acts[i]
                _apply(sim, s, k, src)
        finally:
            sim.auto_q.clear()
            sim.best_fin = math.inf
        if not sim.done(s):
            return None
        return s, acts[:end], ckpts

    def accept(self, acts, ckpts):
        self.ref, self.ckpts = acts, ckpts


def _mutate(rng, sim: Sim, acts: list, keys: list) -> None:
    """Apply one to three random edits to the action list in place."""
    for _ in range(rng.choice((1, 1, 2, 3))):
        r = rng.random()
        n = len(acts)
        if r < 0.25 and n > 1:
            i = rng.randrange(n - 1)
            acts[i], acts[i + 1] = acts[i + 1], acts[i]
        elif r < 0.45 and n > 1:
            i = rng.randrange(n)
            a = acts.pop(i)
            acts.insert(max(0, min(n - 1, i + rng.randint(-6, 6))), a)
        elif r < 0.6 and n:
            i = rng.randrange(n)
            if acts[i][0] not in sim.stage:
                acts.pop(i)
        elif r < 0.8:
            q = rng.random()
            if q < 0.25 and len(sim.sources) > 1:
                a_src, b_src = rng.sample(sim.sources, 2)
                pos = rng.randrange(n + 1)
                for _k in range(rng.choice((1, 1, 2, 3, 4))):  # swap a whole group of villagers
                    acts.insert(pos, ("move", f"{a_src}->{b_src}"))
                continue
            if q < 0.32:
                a = ("lure", None)
            elif q < 0.65:
                a = ("villager", rng.choice(sim.sources))
            else:
                a = (rng.choice(keys), None)
                if sim.items[a[0]].kind in ("tech", "age") and any(x[0] == a[0] for x in acts):
                    continue
            acts.insert(rng.randrange(n + 1), a)
        elif n:
            i = rng.randrange(n)
            if acts[i][0] in ("villager", AUTO):
                acts[i] = (acts[i][0], rng.choice(sim.sources))
            elif acts[i][0] in BUILDER_OPTIONS:  # try another crew size for this building
                acts[i] = (acts[i][0], rng.choice(BUILDER_OPTIONS[acts[i][0]]))
            elif acts[i][0] == "move":
                a_src = acts[i][1].split("->")[0]
                acts[i] = ("move", f"{a_src}->{rng.choice(sim.sources)}")


LS_T0_FRAC = 0.002  # annealing start temperature, as a fraction of the starting objective
LS_STALL_FRAC = 0.2  # return to the best build order after this fraction of the budget without a new best


def local_search(sc: Scenario, genome, seconds: float = 30.0, seed: int = 0, log=None,
                 sim: Sim | None = None, cb=None, stop=None, phase: str = "Refining",
                 partial: bool = False, schedule: tuple = (0.0, 1.0), temp0: float | None = None):
    """Simulated annealing on the action list, using the simulator as evaluator.

    A worse build order is accepted with probability exp(-worsening / T); T falls to zero over the time budget,
    so the end is plain hill climbing. The best build order seen is returned. A run that is one slice of a longer
    search (see refine_parallel) passes the part of the cooling schedule it covers and the starting temperature."""
    import random
    import time

    rng = random.Random(seed)
    sim = sim or Sim(sc)
    sim.best_fin = math.inf
    combo = genome[0]
    rp = _Replayer(sim, combo)
    first = rp.run(list(genome[1]), math.inf)
    if first is None:
        return None
    s0, acts0, ck0 = first
    rp.accept(acts0, ck0)
    cur_obj = best_obj = sim.obj(s0)
    best_acts, best_state, best_ck = acts0, s0, ck0
    t0 = LS_T0_FRAC * cur_obj if temp0 is None else temp0
    keys = [k for k in sim.items if k != "villager" and k in sim.allowed]
    start = time.time()
    deadline = start + seconds
    last_best_t = start
    last_cb, dirty = 0.0, False
    if cb:
        cb(phase, best_state.fin, _events(sim, best_state), partial)
    it = 0
    while True:
        now = time.time()
        if now >= deadline or (stop and it % 50 == 0 and stop()):
            break
        it += 1
        frac = schedule[0] + (schedule[1] - schedule[0]) * (now - start) / seconds
        temp = t0 * (1.0 - frac) ** 2
        if now - last_best_t > LS_STALL_FRAC * seconds and rp.ref is not best_acts:
            rp.accept(best_acts, best_ck)  # stalled: go back to the best build order
            cur_obj, last_best_t = best_obj, now
        acts = list(rp.ref)
        _mutate(rng, sim, acts, keys)
        # a run that cannot be accepted (even by the annealing) is abandoned once it passes this time
        limit = cur_obj + 8.0 * temp + 1e-6
        res = rp.run(acts, limit)
        if res is None:
            continue
        s, used, ck = res
        o = sim.obj(s)
        d = o - cur_obj
        if d <= 1e-9 or (temp > 0 and o < limit and rng.random() < math.exp(-d / temp)):
            rp.accept(used, ck)
            cur_obj = o
            if o < best_obj - 1e-9 or (o <= best_obj + 1e-9 and len(used) <= len(best_acts)):
                if o < best_obj - 1e-9:
                    last_best_t = now
                    if log:
                        log(f"iter {it}: {o:.1f}s")
                best_obj, best_acts, best_state, best_ck = o, used, s, ck
                dirty = True
                if cb and now - last_cb > 0.3:
                    cb(phase, best_state.fin, _events(sim, best_state), partial)
                    last_cb, dirty = now, False
    if cb and dirty:
        cb(phase, best_state.fin, _events(sim, best_state), partial)
    sim.best_fin = math.inf
    return SearchResult(best_state.fin, _events(sim, best_state), sc, it, genome=(combo, best_acts),
                        state=best_state, score=best_obj, idle_s=best_state.idle)


def _ls_worker(sc, genome, seconds, seed, schedule=(0.0, 1.0), temp0=None):
    """Runs in a worker process: one randomised local search; returns plain picklable data."""
    r = local_search(sc, genome, seconds, seed=seed, schedule=schedule, temp0=temp0)
    if r is None:
        return None
    return r.score, r.finish_s, r.events, r.genome, r.idle_s


def refine_parallel(sc: Scenario, best: SearchResult, seconds: float, workers: int, cb=None, stop=None,
                    round_s: float = 8.0, log=None) -> SearchResult:
    """Several seeded local searches per round, all starting from the best build order so far."""
    import time
    from concurrent.futures import ProcessPoolExecutor

    begin = time.time()
    end = begin + seconds
    seed = 1000
    temp0 = LS_T0_FRAC * best.score  # one cooling schedule across all rounds
    with ProcessPoolExecutor(workers) as ex:
        while time.time() < end and not (stop and stop()):
            now = time.time()
            budget = min(round_s, end - now)
            sched = ((now - begin) / seconds, (now + budget - begin) / seconds)
            futs = [ex.submit(_ls_worker, sc, best.genome, budget, seed + i, sched, temp0) for i in range(workers)]
            seed += workers
            round_best = None
            for f in futs:
                res = f.result()
                if res is not None and (round_best is None or res[0] < round_best[0]):
                    round_best = res
            if round_best is not None and round_best[0] < best.score - 1e-9:
                score, fin, events, genome, idle = round_best
                best = SearchResult(fin, events, sc, genome=genome, score=score, idle_s=idle)
                if log:
                    log(f"refine: {score:.1f}")
            if cb:
                cb("Final refinement (parallel)", best.finish_s, best.events, False)
    return best


def optimize(sc: Scenario, beam_widths=(30,), ls_seconds: float = 30.0, stage_ls_seconds: float = 15.0,
             log=None, cb=None, stop=None, workers: int = 1, warm_start_staged: bool = False) -> SearchResult:
    """Direct beam search to the full target (no age-by-age rushing); staged search only as a fallback.

    With warm_start_staged the staged beam (reliable at finding *a* solution, but biased towards early
    age-ups) is also run, and every candidate is refined by local search with the full-target
    objective, keeping the winner. In testing this was not consistently better than direct, so it is
    opt-in. `stage_ls_seconds` only affects the staged candidate.
    """
    def attempt(label, **kw):
        if stop and stop():
            return None
        if cb:
            cb(label, None, None, True)
        r = beam_search(sc, log=log, cb=cb, stop=stop, **kw)
        return r if r.finish_s is not None else None

    w0 = beam_widths[0]
    cands = []
    for w in beam_widths:
        cands.append(attempt("Direct beam search", width=w, staged=False))
    if warm_start_staged or all(c is None for c in cands):
        cands.append(attempt("Staged beam search (warm start)", width=w0, staged=True,
                             stage_ls_seconds=stage_ls_seconds))
    if all(c is None for c in cands):
        if log:
            log("no solution; retrying with a wider beam")
        cands.append(attempt("Retrying (wider beam)", width=w0 * 2, staged=False))
    cands = [c for c in cands if c is not None]
    best = min(cands, key=lambda c: c.score) if cands else None
    if best is None:
        return SearchResult(None, pd.DataFrame(columns=EVENT_COLS), sc)
    if ls_seconds > 0 and not (stop and stop()):
        if workers > 1:
            try:
                return refine_parallel(sc, best, ls_seconds, workers, cb=cb, stop=stop, log=log)
            except Exception as e:  # e.g. process pools unavailable: fall back to a single search
                if log:
                    log(f"parallel refinement unavailable ({e!r}); using one worker")
        # Refine every candidate (sharing the time) and keep the winner *after* refinement: a staged
        # candidate that looks best before refining can be stuck in a rushed-age basin.
        refined = []
        for i, c in enumerate(cands):
            if stop and stop():
                refined.append(c)
                continue
            r = local_search(sc, c.genome, ls_seconds / len(cands), log=log, cb=cb, stop=stop,
                             phase=f"Final refinement ({i + 1}/{len(cands)})", partial=False)
            if r is None:
                warnings.warn("refinement skipped: a candidate build order did not replay to the target",
                              RuntimeWarning, stacklevel=2)
            refined.append(r if r is not None and r.score <= c.score else c)
        best = min(refined, key=lambda c: c.score)
        if log:
            log(f"refined scores: {[round(c.score) for c in refined]}")
    return best
