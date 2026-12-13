"""Command-line entry points."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .catalog import build_catalog, civ_names
from .params import DEFAULT_MAP, MAPS, Scenario


def gui() -> None:
    """Launch the Streamlit GUI (`aoe2-gui`). Extra arguments are passed to `streamlit run`."""
    from streamlit.web import cli as stcli

    app = Path(__file__).resolve().parent / "gui" / "app.py"
    sys.argv = ["streamlit", "run", str(app)] + sys.argv[1:]
    sys.exit(stcli.main())


def _parse_target(pairs: list[str]) -> dict[str, int]:
    target = {}
    for pair in pairs:
        key, _, count = pair.partition("=")
        target[key] = int(count or 1)
    return target


def main(argv: list[str] | None = None) -> None:
    """`aoe2-opt`: optimise a build order from the terminal and print it."""
    from .search import optimize

    ap = argparse.ArgumentParser(prog="aoe2-opt", description="Find the fastest AoE2 build order for a target.")
    ap.add_argument("target", nargs="*", help="item[=count] pairs, e.g. militia=3 up_75 age_castle")
    ap.add_argument("--civ", default="Vikings", choices=civ_names())
    ap.add_argument("--map", default=DEFAULT_MAP, choices=list(MAPS), dest="map_name")
    ap.add_argument("--beam", type=int, default=30, help="beam width")
    ap.add_argument("--refine", type=float, default=15.0, help="local-search seconds")
    ap.add_argument("--workers", type=int, default=1, help="parallel local searches (one CPU core each)")
    ap.add_argument("--allow-tc-idle", action="store_true", help="do not penalise an idle Town Center")
    ap.add_argument("--list", action="store_true", help="list valid target keys for the civ and exit")
    args = ap.parse_args(argv)

    if args.list:
        for key, item in build_catalog(args.civ).items():
            print(f"{key:32s} {item.name}")
        return
    if not args.target:
        ap.error("give at least one target, or use --list")

    scenario = Scenario(civ=args.civ, target=_parse_target(args.target), map_name=args.map_name,
                        no_idle_tc=not args.allow_tc_idle)
    result = optimize(scenario, beam_widths=(args.beam,), ls_seconds=args.refine, workers=args.workers)
    print(f"Finish: {result.finish_s:.0f}s  (TC idle {result.idle_s:.0f}s)")
    print(result.events.to_string(index=False))
