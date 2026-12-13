# Architecture

```
src/aoe2opt/
  catalog.py   Builds the item catalogue (units, buildings, techs, ages) for a civ from data/data.json + data/trees/<CIV>.json
  civbonus.py  Converts data/civ_bonuses.json into the simulator's `Civ` dataclass (lists what it cannot express)
  params.py    Game constants (gather rates, carry capacity, rot, deer, maps), `Civ`, `Scenario`
  model.py     Per-scenario helpers: bake civ cost/time bonuses into items, collect prerequisite closure
  search.py    `Sim` (event-driven simulator), beam search, local search, `optimize`, `timeline`
  icons.py     Downloads and caches item icons (GUI only)
  cli.py       `aoe2-opt` and `aoe2-gui` entry points
  gui/app.py   Streamlit front end
  data/        Bundled game data (aoe2techtree) and parsed civ bonuses
```

## Flow

1. `Scenario` (civ, map, starting villagers/resources, target dict, penalties) describes the problem.
2. `catalog.build_catalog(civ)` produces `Item`s for the nodes the civ's tree marks available (regional buildings such
   as Settlements and Mule Carts become copies in the Mill / Lumber Camp / Mining Camp roles; a Pasture replaces the
   Farm). `civbonus.load_civ` turns the civ's help text into `Civ` fields (costs and times by age, age-up grants,
   build grants, animal food, second resources, ...) that `Sim` bakes into items or applies on events; `model._apply_civ` applies civ discounts; `model._closure`
   adds everything the target needs (buildings, techs, age-ups).
3. `search.Sim` simulates a build order. State advances event to event (building done, villager returns, tech done,
   boar lured, deer arrival). An *action* is: queue an item (waits until affordable and unlocked), train a villager
   onto a resource, move villagers, or lure a boar.
4. `search.optimize` runs a **beam search** over 5-second buckets, keeping the best states per bucket. States are
   ranked by their *estimated final objective* (`Sim.est_obj`): the current time plus the larger of
   - an economy bound (time to gather each resource's shortfall from its current income plus its share of the income
     added by continuous villager production; villager food, house wood and farm wood included), and
   - a production bound (remaining age-ups, building the producer, then the remaining queue split over producers),
   plus the idle, spending and move penalties already incurred.
   Then **local search** (simulated annealing that cools to plain hill climbing) mutates the action list ("genome")
   and re-simulates. A candidate resumes from a checkpoint of the current genome taken before its first changed
   action (`_Replayer`), which is exact and saves re-simulating the shared prefix. The objective is finish time plus
   penalties for Town Center idle time, resources spent, and villager shuffles.
   Fallbacks: wider beam, then a staged (per-age) search, which tends to rush age-ups and is therefore not the default.
   A genome replays exactly: villagers the no-idle autopilot trained are stored as `auto` actions, and a replay only
   hands their resource to the autopilot (issuing them as ordinary actions drifted by float noise).
5. `search.timeline` replays a genome into a per-5-second economy table for the GUI.

## Economy model

- Gather rate per source, with carry capacity and walking distance (`params.gather_eff`); tech multipliers.
- Hunt: sheep and deer sit under the Town Center; deer arrive from 3:00 at one per minute; boar are lured
  (30 s, an assumption); every carcass rots independently and has a gatherer cap.
- Farms hold one villager each and have finite food; farm techs add food per farm.
- Villagers on an exhausted source auto-reassign. Switching resource costs a walk.
- `Scenario.no_idle_tc` auto-queues villagers and penalises idle Town Center time.

## Adding things

- **A constant**: put it in `params.py` with a source comment and register it in `docs/calibration.md`.
- **A civ bonus**: add the schema entry in `docs/research/build_civ_bonuses.py`, regenerate
  `src/aoe2opt/data/civ_bonuses.json`, and extend `civbonus.py` if a new field is needed.
- **A map**: add a `MapPreset` to `MAPS` in `params.py` (resource caps and walk times).

## Known structural debt

`search.py` is large (simulator and search together); splitting `Sim`/`State` into their own module is a
straightforward future cleanup.
