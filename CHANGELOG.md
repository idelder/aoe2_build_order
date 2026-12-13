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
- Parallel refinement keeps one cooling schedule across its rounds (each round used to restart hot). With 4 workers
  it now beats a single worker in the same time on every target tried; the GUI defaults to 4 workers on machines
  with 8+ cores, and the CLI has `--workers`.

## 0.1.0

- Event-driven simulator with beam search and local-search refinement.
- All 56 civilisations with generated unit/tech catalogues and parsed civ bonuses.
- Hunting model: sheep, scout-pushed deer, boar lure, carcass rot; farms, berries, wood, gold, stone.
- No-idle Town Center and villager-shuffle soft penalties.
- Streamlit GUI with live Gantt timeline and economy chart; `aoe2-opt` CLI.
