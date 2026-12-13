# Changelog

## Unreleased

- Fix: a build order no longer drifts when replayed. Autopilot villagers were re-issued as ordinary actions, and
  float noise could later drop target units; local search then skipped refinement without saying so. Autopilot
  villagers are now stored as `auto` actions, and `optimize` warns if a candidate cannot be refined.
- The beam ranks states by an estimated final objective (economy and production time bounds plus incurred
  penalties) instead of a resource-progress score. A wider beam is now reliably no worse, and on the benchmark
  targets the beam's objective fell by 10-70% (e.g. 3 rams + 18 Varangian Guards: 4926 -> 1422).
- Local search uses simulated annealing, resumes candidates from checkpoints, and ignores actions after the target
  is reached.
- Fix: civs were offered every generic unit, tech and building, including ones they lack (the tree files' `NotAvailable`
  status was ignored). Aztecs could build a Stable, Vikings train Paladins, Khitans build Farms.
- Regional buildings: Settlements (Incas, Tupi, Mapuche, Muisca), Mule Carts (Armenians, Georgians), Fortified Church,
  Folwark and the Khitan Pasture are modelled. Before, the Settlement civs and Armenians / Georgians could not reach
  Castle Age.
- Many more civ bonuses are simulated: age-dependent unit and tech costs, age-up grants (Ethiopians, Dravidians,
  Bengalis), Wei, Spanish, Saxons, Wu, Tatars, Goths, Jurchens, Sicilians, Berbers, Portuguese, Shu, Varangians, Poles,
  Gurjaras and others (see docs/calibration.md).
- Existing farms receive farm upgrades in proportion to the food left (update 169123), not its square.
- Parallel refinement keeps one cooling schedule across its rounds (each round used to restart hot). With 4 workers
  it now beats a single worker in the same time on every target tried; the GUI defaults to 4 workers on machines
  with 8+ cores, and the CLI has `--workers`.

## 0.1.0

- Event-driven simulator with beam search and local-search refinement.
- All 56 civilisations with generated unit/tech catalogues and parsed civ bonuses.
- Hunting model: sheep, scout-pushed deer, boar lure, carcass rot; farms, berries, wood, gold, stone.
- No-idle Town Center and villager-shuffle soft penalties.
- Streamlit GUI with live Gantt timeline and economy chart; `aoe2-opt` CLI.
