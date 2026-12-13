# aoe2opt

Age of Empires II: Definitive Edition **build order optimiser**.

Describe where you want to end up (for example *3 battering rams and 18 Varangian Guards*), pick a civilisation and
map, and `aoe2opt` searches for the build order that gets there as fast as possible. It simulates the villager
economy, walking, hunting (with a boar lure and carcass rot), farms, construction, age-ups and unit production, and
accounts for civilisation bonuses.

> **Status: alpha.** Feudal timings agree with community build orders to within roughly 6 seconds, but several
> constants are still assumptions. See [docs/calibration.md](docs/calibration.md) for what is sourced and what is not.

## Install

```bash
pip install "aoe2opt[gui] @ git+https://github.com/idelder/aoe2_build_order"   # GUI + library + CLI
pip install "git+https://github.com/idelder/aoe2_build_order"                  # library + CLI only
```

From a clone (using [uv](https://docs.astral.sh/uv/)):

```bash
git clone https://github.com/idelder/aoe2_build_order && cd aoe2_build_order
uv sync --all-extras
```

Requires Python 3.10+. Game data (unit and tech stats for all 56 civilisations) ships with the package. Icons are
downloaded on first use into `~/.cache/aoe2opt` (set `AOE2OPT_CACHE` to change this).

## Use

### GUI

```bash
aoe2-gui            # or: uv run aoe2-gui
```

Choose civ, map and starting conditions in the sidebar, pick the units, buildings, techs and ages you want, and press
**Optimise**. The build order, a Gantt timeline (villager training vs. walking, age-ups, Town Center rally point) and
an economy chart update live as the search improves.

> **Tip:** the search is heuristic. If it fails to find a build order, or the result looks poor, **widen the beam and
> increase the final-refine time** in the sidebar (and raise *Max game time* for big targets). See the
> [GUI guide](docs/gui.md) for every control.

### Command line

```bash
aoe2-opt --civ Vikings militia=3 up_75              # 3 militia + the Man-at-Arms upgrade
aoe2-opt --civ Vikings battering_ram=3 varangian_guard=18 --refine 60
aoe2-opt --civ Vikings battering_ram=3 varangian_guard=18 --beam 100 --refine 300   # harder target: wider beam, more time
aoe2-opt --civ Vikings battering_ram=3 varangian_guard=18 --refine 120 --workers 4  # parallel refinement
aoe2-opt --civ Mongols --list                        # list valid target keys
```

### Python

```python
from aoe2opt.params import Scenario
from aoe2opt.search import optimize

scenario = Scenario(civ="Vikings", target={"battering_ram": 3, "varangian_guard": 18})
result = optimize(scenario, beam_widths=(30,), ls_seconds=30)
print(result.finish_s)
print(result.events)       # pandas DataFrame, one row per action
```

## How it works

A fast event-driven simulator scores candidate build orders. A **beam search**, ranking partial build orders by
an estimate of their final finish time, builds a good order from scratch, and a **local search** (simulated annealing
over the action list) polishes it. Soft penalties keep the Town Center producing
villagers and discourage needless villager reshuffling. See [docs/architecture.md](docs/architecture.md).

## Documentation

- [GUI guide](docs/gui.md): every control, and how to tune search effort
- [Architecture](docs/architecture.md): modules, simulator model, search
- [Calibration and assumptions](docs/calibration.md): every constant, its source, and validation against real build orders
- [Research notes](docs/research): raw sourced data (build orders, civ bonuses, building prerequisites)
- [Contributing](CONTRIBUTING.md)

## Limitations

No market or trade, no extra Town Centers unless they are a target, and the civilisation bonuses the model cannot
express (combat, fishing, trade, garrisons) are listed in `Civ.unmodelled` rather than simulated. Treat results as a
strong starting point.

## Licence

MIT. Game data is derived from [SiegeEngineers/aoe2techtree](https://github.com/SiegeEngineers/aoe2techtree); icons
come from that project and [qwyt/aoe2-icon-resources](https://github.com/qwyt/aoe2-icon-resources) and belong to their
owners. Age of Empires II is a trademark of Microsoft; this project is unaffiliated.
