# Contributing

```bash
uv sync --all-extras
uv run pytest -m "not slow"     # fast unit tests
uv run pytest                   # everything, including end-to-end searches
uv run ruff check src tests
```

## Guidelines

- **Every game constant needs a source.** Add it to `src/aoe2opt/params.py` with a comment, and list it in
  [docs/calibration.md](docs/calibration.md) as *sourced* (with URL) or *assumption*.
- **Model changes need a test** in `tests/` that would fail without the change (see `tests/test_deer.py`).
- **Compare against real build orders** when changing economy behaviour; the Feudal-click check in
  `tests/test_optimize.py` guards against drift.
- Game data lives in `src/aoe2opt/data/` (from SiegeEngineers/aoe2techtree). `civ_bonuses.json` is generated;
  see `docs/research/build_civ_bonuses.py`.
- Keep modules focused (see [docs/architecture.md](docs/architecture.md)) and prefer small, commented functions.

## Reporting wrong behaviour

Open an issue with the civ, map, target, and what looked unrealistic (e.g. "villagers sit on boar for two minutes").
Most past fixes came from exactly this kind of report.
