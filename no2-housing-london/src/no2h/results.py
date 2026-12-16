"""One results file for the whole project, so the report quotes the notebooks and nothing else.

Each notebook ends by calling `save("section", key=value, ...)`; `results/results.json` is committed.
`report/build.py` fills every `{{section.key}}` (or `{{section.key:.1f}}`) in `report/report.src.md`
from it and stops if any placeholder has no value, so a number in the report can only come from a run.
"""
import json

import numpy as np

from .paths import ROOT

FILE = ROOT / "results" / "results.json"


def _plain(v):
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def load():
    return json.loads(FILE.read_text()) if FILE.exists() else {}


def save(section, **values):
    """Merge values into one section; locked, so notebooks can run in parallel."""
    import fcntl
    FILE.parent.mkdir(exist_ok=True)
    with open(FILE.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        r = load()
        r.setdefault(section, {}).update(_plain(values))
        FILE.write_text(json.dumps(r, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return r[section]
