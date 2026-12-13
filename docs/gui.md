# Using the GUI

Start it with `aoe2-gui` (or `uv run aoe2-gui`) and open the printed URL (default <http://localhost:8501>).
Extra arguments go to Streamlit, e.g. `aoe2-gui --server.port 8599 --server.headless true`.

## Workflow

1. **Set the starting conditions** in the sidebar.
2. **Pick the target end state** in the main panel.
3. Press **Optimise**. Results stream in live; press **Stop** at any time to keep the best build order found so far.
4. Read the result: build order list, timeline, economy chart.

## Sidebar

### Starting conditions

| Control | Meaning |
|---|---|
| Civilisation | All 56 civs; their unit/tech availability and economy/cost bonuses are applied. |
| Map | Resource layout and walking distances: **Arabia (deer)** (4 scout-pushed deer), **Arabia (chickens)** (7 wild chickens about a 10 s walk from the Town Center, no deer; the optimiser may build a chicken Mill beside them, which cuts the walk to 2 tiles), **Black Forest** (unlimited forest woodline, a 15 s walk away; same stragglers as Arabia; boars known from the start), and Arena. On the other maps boars cannot be lured before 1:00. |
| Starting villagers, Food/Wood/Gold/Stone | Starting state (defaults: 3 villagers, 200 food, 200 wood, 100 gold, 200 stone). |
| Max game time | The search gives up beyond this. Raise it for very large targets (Imperial armies). |
| No idle Town Center | On by default. The simulator keeps the TC producing villagers whenever it can, and the optimiser heavily penalises idle TC seconds. Turn it off to see the purest fastest-finish order, which may leave the TC idle. |

### Search effort

The optimiser is a heuristic search, not an exact solver. **Bigger or harder targets may need a wider beam and more
search time before a solution is found at all, and more effort usually gives a faster build order.**

| Control | Effect | When to raise it |
|---|---|---|
| **Beam width** (10-100) | How many partial build orders are kept at each point in time. Wider explores more alternatives, but is slower. | No build order is found, or the result looks poor. Try 60, then 100. |
| **Final refine (s)** (0-900) | How long the local search spends improving the best build order (reordering and retiming actions). | The finish time is still dropping when it ends, or after widening the beam. Long targets (several ages, 15+ units) benefit from several minutes. |
| Parallel workers | Runs several seeded refinements at once during the final refine, each round continuing from the best build order so far. Defaults to 4 on machines with 8+ cores. In testing (60 s refine) 4 workers beat 1 on every target tried. | Raise it if you have spare cores; lower it to 1 on a small machine. |
| Also try staged search | Experimental. Also runs an age-by-age search and keeps whichever result is better after refinement. Staged search tends to rush age-ups, so it is off by default. | The direct search fails on a target spanning several ages. |
| Staged per-stage refine | Refine seconds for each stage of the staged search (only active when the box above is ticked). | |

**If no solution is found:**

1. Widen the beam.
2. Increase *Final refine*.
3. Raise *Max game time*.
4. Check the target is reachable (prerequisites are added automatically, but a civ may simply lack the unit).
5. Try the staged-search option.

The search already retries internally with a wider beam and a staged fallback, but a very hard target can still need a
manual increase.

**Results are not guaranteed optimal.** Two runs can differ slightly. If a result looks suspicious, rerun with a wider
beam and longer refine and compare finish times; the lower one is better.

## Target end state

Targets are grouped in tabs by the building that produces them, plus ages, techs and buildings. For each unit set a
**count**; for techs tick **Research**. Prerequisites (buildings, ages, upgrades, houses) are added automatically. The
selected targets are summarised under the tabs.

Two targets are useful for booming builds:

- **Villagers** (Units tab, under Town Center): the *total* villagers you want, including the starting ones (up to
  `Limits.max_villagers`).
- **Town Center** (Buildings tab): the *total* Town Centers you want, including the starting one (up to
  `Limits.max_town_centers`). It forces Castle Age. Villagers trained at an extra Town Center walk half as far to
  their first task. Without this target the optimiser only builds one if a late-game target makes it worthwhile.

A count above the allowed maximum is cleared and a warning is shown.

## Reading the results

- **Best finish time / Status / Elapsed.** While the search is still working towards the full target the metric reads
  *Best so far (sub-goal)*; it becomes *Best finish time* once the complete target has been reached.
- **Build order.** Actions in time order with icons: what to queue, which resource each new villager goes to, boar
  lure, resource shifts.
- **Timeline.** A Gantt chart of every action. Villager *training* (at the Town Center) and *walking* are shown
  separately, with age-up markers, a running villager total, and the Town Center rally point (the resource the next
  villager is sent to).
- **Economy.** Hover along the time axis to see stock, gathered resources and how many villagers are on each task.

## Assumptions to be aware of

The simulator is only as good as its constants. Notably: deer arrive scout-pushed from 3:00 at one per minute, the
boar lure takes 30 s, and Town Center-to-source walking times are estimates. See [calibration.md](calibration.md).
