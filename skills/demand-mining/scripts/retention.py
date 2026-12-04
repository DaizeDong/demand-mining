"""Expiry of demand-mining's temporary collection material.

Only the machine-local `corpus` and `pseudo-maps` trees expire: corpora written by manual collection
or dropped there by hand after the product's privacy /raw_retention_days, pseudonym maps after
/pseudo_map_retention_days, both judged by file modification time. Nothing in the companion
expires: the pool, runs, receipts and the salt are kept, and the companion's history keeps every
version anyway.

Usage: python retention.py plan|expire [--config-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import time
import uuid

import storage

AREAS = (("corpus", "raw_retention_days", 14), ("pseudo-maps", "pseudo_map_retention_days", 7))


def _policy(cfg):
    privacy = cfg.get("privacy", {})
    result = {}
    for address, key, default in AREAS:
        value = privacy.get(key, default)
        if type(value) is not int or value <= 0:
            raise ValueError(key + " must be a positive integer")
        result[address] = value
    return result


def due(cfg, now=None):
    """(path, bytes) of every expired file in the local temporary trees."""
    now = time.time() if now is None else now
    found = []
    for address, days in _policy(cfg).items():
        for path, _ in storage.layout().entries(address):
            info = path.lstat()
            if path.is_file() and not path.is_symlink() and now - info.st_mtime >= days * 86400:
                found.append((path, info.st_size))
    return found


def expire(cfg, now=None):
    """Remove expired temporary files; returns counts only, never names or contents."""
    removed, size = 0, 0
    for path, length in due(cfg, now):
        path.unlink()
        removed, size = removed + 1, size + length
    return {"status": "applied" if removed else "clean", "files": removed, "bytes": size}


def write_corpus(name, content):
    """Write collected bytes into the local corpus tree, where they expire with the raw limit."""
    path = storage.layout().write_path("corpus", sub=name)
    tmp = path.with_name("." + path.name + "." + uuid.uuid4().hex + ".tmp")
    tmp.write_bytes(content)
    os.replace(tmp, path)
    return path


def main():
    from lib import load_config
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("plan", "expire"))
    parser.add_argument("--config-dir")
    args = parser.parse_args()
    if args.config_dir:
        os.environ[storage.ENV] = args.config_dir
    cfg = load_config()
    if args.action == "plan":
        rows = due(cfg)
        report = {"status": "plan", "files": len(rows), "bytes": sum(size for _, size in rows),
                  "paths": [Path(path).name for path, _ in rows]}
    else:
        report = expire(cfg)
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
