"""Download and cache item icons from github.com/qwyt/aoe2-icon-resources."""
from __future__ import annotations

import base64
import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .catalog import Item

# Icons are downloaded on first use into a per-user cache (override with AOE2OPT_CACHE).
CACHE = Path(os.environ.get("AOE2OPT_CACHE", Path.home() / ".cache" / "aoe2opt")) / "icons"
TREE_URL = "https://api.github.com/repos/qwyt/aoe2-icon-resources/git/trees/HEAD?recursive=1"
RAW = "https://raw.githubusercontent.com/qwyt/aoe2-icon-resources/HEAD/"
_tree: set[str] | None = None


def _paths() -> set[str]:
    global _tree
    if _tree is None:
        CACHE.mkdir(parents=True, exist_ok=True)
        f = CACHE / "_tree.json"
        if not f.exists():
            with urllib.request.urlopen(TREE_URL, timeout=20) as r:
                tree = json.load(r)["tree"]
            f.write_text(json.dumps([x["path"] for x in tree]))
        _tree = set(json.loads(f.read_text()))
    return _tree


# Fallback source: SiegeEngineers/aoe2techtree img/{Unit,Building,Tech}/<id>.png
RAW2 = "https://raw.githubusercontent.com/SiegeEngineers/aoe2techtree/master/"
TREE2_URL = "https://api.github.com/repos/SiegeEngineers/aoe2techtree/git/trees/master?recursive=1"
_tree2: set[str] | None = None


def _paths2() -> set[str]:
    global _tree2
    if _tree2 is None:
        f = CACHE / "_tree2.json"
        if not f.exists():
            with urllib.request.urlopen(TREE2_URL, timeout=30) as r:
                tree = json.load(r)["tree"]
            f.write_text(json.dumps([x["path"] for x in tree if x["path"].startswith("img/")]))
        _tree2 = set(json.loads(f.read_text(encoding="utf-8-sig")))
    return _tree2


def _candidates(it: Item) -> list[tuple[str, str]]:
    """(source, path) to try, best first. Upgrade techs fall back to the unit icon."""
    folder = "objects" if it.kind in ("unit", "building") else "technologies"
    folder2 = {"unit": "Unit", "building": "Building"}.get(it.kind, "Tech")
    out = [("1", f"{folder}/{it.data_id}"), ("2", f"img/{folder2}/{it.data_id}")]
    if it.kind == "tech" and it.unit_id is not None:
        out += [("1", f"objects/{it.unit_id}"), ("2", f"img/Unit/{it.unit_id}")]
    return [(s, f"{p}.{e}") for s, p in out for e in ("png", "jpg")]


def icon_path(it: Item) -> Path | None:
    try:
        known = {"1": _paths(), "2": _paths2()}
        base = {"1": RAW, "2": RAW2}
        for src, p in _candidates(it):
            if p in known[src]:
                dest = CACHE / (src + "_" + p.replace("/", "_"))
                if not dest.exists():
                    with urllib.request.urlopen(base[src] + p, timeout=20) as r:
                        dest.write_bytes(r.read())
                return dest
    except Exception:
        return None
    return None


def prefetch(items: dict[str, Item]) -> dict[str, Path | None]:
    _paths()
    _paths2()
    with ThreadPoolExecutor(8) as ex:
        return dict(zip(items, ex.map(icon_path, items.values()), strict=True))


def data_uri(path: Path | None) -> str | None:
    if path is None or not path.exists():
        return None
    mime = "image/jpeg" if path.suffix == ".jpg" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()
