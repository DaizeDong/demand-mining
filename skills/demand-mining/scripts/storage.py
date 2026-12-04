"""Where demand-mining keeps things: addresses of the repository's layout.json, never path literals.

The tree in layout.json decides every path; code asks for an address:

    storage.path("demands")                        # <companion>/data/demands.jsonl
    storage.path("run-state", run=key)             # <companion>/data/runs/<key>/state.json
    storage.local("corpus", "2026-12-01.json")     # <local root>/corpus/2026-12-01.json

The companion is found by fleet_guards.runtime: an explicit --config-dir, then DEMAND_MINING_CONFIG,
then the proven sibling demand-mining-config. There is no fallback into this repository; a write
with no companion raises. Paths stored inside records are relative to the companion root
(`relative()`), so a moved or recloned companion still reads its own history (`resolve()`).
"""
from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILL = "demand-mining"
ENV = "DEMAND_MINING_CONFIG"


class Uninitialized(RuntimeError):
    """No PRIVATE companion is selected."""


@lru_cache(maxsize=4)
def _layout(pointer, explicit=None):
    # `pointer` (the current DEMAND_MINING_CONFIG) only keys the cache; fleet_guards reads the
    # environment itself and proves the selection.
    try:
        from fleet_guards.runtime import layout
    except ImportError as exc:
        raise ImportError('fleet_guards is not installed; run: pip install -e "$(git config --get fleet.guards)"') from exc
    return layout(source_root=str(ROOT), companion=explicit)


def layout():
    """The compiled layout bound to the companion that DEMAND_MINING_CONFIG (or the sibling) selects."""
    return _layout(os.environ.get(ENV) or None)


def companion_root(override=None):
    """The selected companion root, or None when none is selected."""
    if override is not None:
        path = Path(override).expanduser()
        if not path.is_dir():
            raise ValueError("explicit companion is not an existing directory")
        return _layout(None, str(path.resolve())).companion_root()
    return layout().companion_root(required=False)


def root():
    found = companion_root()
    if found is None:
        raise Uninitialized("DATA is uninitialized; configure a PRIVATE companion (" + ENV + ")")
    return Path(found)


def path(address, **params):
    """Absolute path of a companion node; raises when no companion is selected."""
    root()
    return layout().path(address, **params)


def local(address, sub=None):
    """Absolute path inside a machine-local tree (locks, corpus, pseudo-maps, scratch)."""
    root()
    return layout().path(address, sub=sub) if sub is not None else layout().path(address)


def relative(value):
    """Companion-relative POSIX path of an absolute companion path, as stored in records."""
    return Path(value).resolve().relative_to(root().resolve()).as_posix()


def resolve(stored):
    """Absolute path of a path stored in a record (companion-relative)."""
    stored = Path(stored)
    return stored if stored.is_absolute() else root() / stored


def lock_path(target=None, name=None):
    """The machine-local lock guarding a companion file or folder (or a named resource)."""
    key = name if name is not None else relative(target)
    return local("locks", key + ".lock")
