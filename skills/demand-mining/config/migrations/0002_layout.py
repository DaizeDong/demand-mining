"""Transition 1 -> 2: rewrite a demand-mining companion into the layout.json tree.

Version 1 grew from what the skill happened to write: pool/ for runtime state, data/ for whatever an
operator left, run parts split between pool/runs/<run>/ and pool/scheduled/<binding>/<run>/, locks
and staging beside the data, and absolute companion paths inside run records. Version 2 is the tree
in layout.json (frozen copy: ../layouts/v2.json):

    pool/demands.jsonl                                  -> data/demands.jsonl
    pool/runs/<run>/<part>.json                         -> data/runs/<run>/<part>.json
    pool/runs/<run>/archive/digests/<yyyy>/<day>.md     -> data/runs/<run>/digest.md
    pool/scheduled/<binding>/<run>/{handoff,caller}.json -> data/runs/<run>/
    pool/scheduled/<binding>/<run>/classification-<h>.json -> data/runs/<run>/batches/<h>.json
    pool/scheduled/<binding>/active.json                -> data/bindings/<binding>/eod.json
    pool/scheduled/<binding>/checkpoint-pending.json    -> data/bindings/<binding>/eod-checkpoint.json
    pool/implicit/<binding>/{active,completed}.json     -> data/bindings/<binding>/direct{,-history}.json
    pool/.daily-summary-<binding>.json                  -> data/bindings/<binding>/summary.json
    pool/card-deliveries/<event>/{state,receipt}.json   -> data/card-events/<event>/
    pool/quarantine/privacy-hold-<h>.json               -> data/quarantine/<h>.json
    pool/logs/**                                        -> data/logs/**
    pool/digests/**, data/** (v1), metrics/**, runbooks/** -> data/history/** (kept, read by no code)
    secrets/pseudonym_hmac_salt                         -> secrets/pseudonym-salt (same bytes)
    locks, staging, backup indexes, retention control, .gitkeep, .last_summary, secrets/README.md -> deleted

Then every stored companion path in run records (state, manifest, caller, direct pointer) is
rewritten to its companion-relative v2 path and each state's manifest hash is recomputed; no other
byte changes. Values never appear here: rules are patterns over the companion's own file list.

The plan is computed once and saved in <companion>/.git/skill-migrate/0002/plan.json, so a resumed
apply follows the same plan; every step checks its own state (source present, destination absent),
so an interrupted apply resumes. Tracked pre-images stay in the companion's Git history. After the
moves it runs `config_cli.py migrate --apply`, which writes the generated .gitignore, the stamp and
.companion and stages them; regenerate the README, review `git diff --cached`, commit.

Usage: python 0002_layout.py [--config-dir DIR] [--apply]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HEX64, HEX = r"[0-9a-f]{64}", r"[0-9a-f]+"
KEEP = {".companion", ".gitignore", ".skill-config.json", "README.md", "automation/tasks.local.json"}
RUN_PARTS = {"plan.json", "state.json", "cards.json", "manifest.json", "receipt.json", "cursor.json"}
RULES = [
    (rf"pool/demands\.jsonl", "data/demands.jsonl"),
    (rf"pool/runs/({HEX64})/({'|'.join(re.escape(p) for p in sorted(RUN_PARTS))})", r"data/runs/\1/\2"),
    (rf"pool/runs/({HEX64})/archive/digests/\d{{4}}/[0-9TZ-]+\.md", r"data/runs/\1/digest.md"),
    (rf"pool/scheduled/{HEX64}/({HEX64})/(handoff|caller)\.json", r"data/runs/\1/\2.json"),
    (rf"pool/scheduled/{HEX64}/({HEX64})/classification-({HEX64})\.json", r"data/runs/\1/batches/\2.json"),
    (rf"pool/scheduled/({HEX64})/active\.json", r"data/bindings/\1/eod.json"),
    (rf"pool/scheduled/({HEX64})/checkpoint-pending\.json", r"data/bindings/\1/eod-checkpoint.json"),
    (rf"pool/implicit/({HEX64})/active\.json", r"data/bindings/\1/direct.json"),
    (rf"pool/implicit/({HEX64})/completed\.json", r"data/bindings/\1/direct-history.json"),
    (rf"pool/\.daily-summary-({HEX64})\.json", r"data/bindings/\1/summary.json"),
    (rf"pool/card-deliveries/({HEX64})/(state|receipt)\.json", r"data/card-events/\1/\2.json"),
    (rf"pool/quarantine/privacy-hold-([0-9a-f]{{32}})\.json", r"data/quarantine/\1.json"),
    (r"pool/logs/(.+)", r"data/logs/\1"),
    (r"pool/digests/(.+)", r"data/history/digests/\1"),
    (r"secrets/pseudonym_hmac_salt", "secrets/pseudonym-salt"),
    (r"(metrics|runbooks)/(.+)", r"data/history/\1/\2"),
]
DELETE = [
    r"(.+/)?\.lock", r".+\.lock", r"\.staging/.*", r"\.demand-backup-index-.*",
    r"pool/\.gitkeep", r"pool/\.last_summary", r"pool/retention/[^/]+\.json",
    r"secrets/README\.md", r"secrets/\.gitkeep", r"data/\.gitkeep", r"(.+/)?__pycache__/.+",
]
DATA_V1 = r"data/(.+)"
WORKSPACE = Path(".git") / "skill-migrate" / "0002"


def git(root, *args, check=True):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")
    if check and result.returncode:
        raise RuntimeError("git %s failed (exit %d)" % (args[0], result.returncode))
    return result


def files(root):
    """Every file under the companion except .git: tracked, untracked and ignored."""
    out = []
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in names:
            out.append((Path(dirpath) / name).relative_to(root).as_posix())
    return sorted(out)


def target(rel):
    """("move", destination) | ("delete", None) | ("keep", None) | ("unmapped", None) for a v1 path."""
    if rel in KEEP or rel.startswith("config/"):
        return "keep", None
    if any(re.fullmatch(p, rel) for p in DELETE):
        return "delete", None
    for pattern, replacement in RULES:
        if re.fullmatch(pattern, rel):
            return "move", re.sub(pattern, replacement, rel)
    m = re.fullmatch(DATA_V1, rel)
    if m:
        return "move", "data/history/" + m.group(1)
    return "unmapped", None


def make_plan(root):
    tracked = set(git(root, "ls-files", "-z").stdout.split("\0")) - {""}
    moves, deletes, unmapped, seen = [], [], [], {}
    for rel in files(root):
        kind, dest = target(rel)
        if kind == "move":
            if dest in seen:
                unmapped.append("%s and %s both map to %s" % (seen[dest], rel, dest))
            seen[dest] = rel
            moves.append({"from": rel, "to": dest, "tracked": rel in tracked})
        elif kind == "delete":
            deletes.append({"path": rel, "bytes": (root / rel).stat().st_size, "tracked": rel in tracked})
        elif kind == "unmapped":
            unmapped.append(rel)
    # Moves out of v1 data/ go first: v2 nodes also live under data/.
    moves.sort(key=lambda m: (not m["from"].startswith("data/"), m["from"]))
    return {"transition": "0002", "moves": moves, "deletes": deletes, "unmapped": unmapped}


def _serialize(value):
    # The skill's own record writer (data_safety.atomic_json), so only rewritten values change.
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def stored(value, table):
    """A stored companion path (absolute v1, relative v1 or already v2) as its v2 relative path."""
    if not isinstance(value, str) or not value:
        return value
    parts = re.split(r"[\\/]+", value)
    if "pool" in parts:
        rel = "/".join(parts[len(parts) - 1 - parts[::-1].index("pool"):])
        return table.get(rel) or target(rel)[1] or value
    return value


def rewrites(root, table):
    """{relative v2 path: new bytes} for every run record that stores a companion path."""
    out = {}
    runs = root / "data" / "runs"
    for run in sorted(runs.iterdir()) if runs.is_dir() else []:
        manifest_file, state_file, caller_file = run / "manifest.json", run / "state.json", run / "caller.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.is_file() else None
        if manifest is not None:
            for item in manifest.get("artifacts", []):
                item["path"] = stored(item.get("path"), table)
            out[manifest_file] = _serialize(manifest)
        if state_file.is_file():
            state = json.loads(state_file.read_text(encoding="utf-8"))
            for key in ("manifest_path", "digest_path"):
                if key in state:
                    state[key] = stored(state[key], table)
            if manifest is not None and "manifest_sha256" in state:
                state["manifest_sha256"] = _digest(manifest)
            out[state_file] = _serialize(state)
        if caller_file.is_file():
            caller = json.loads(caller_file.read_text(encoding="utf-8"))
            if caller.get("manifest_path"):
                caller["manifest_path"] = stored(caller["manifest_path"], table)
            out[caller_file] = _serialize(caller)
    bindings = root / "data" / "bindings"
    for direct in sorted(bindings.glob("*/direct.json")) if bindings.is_dir() else []:
        value = json.loads(direct.read_text(encoding="utf-8"))
        if value.get("state_path"):
            value["state_path"] = stored(value["state_path"], table)
        out[direct] = _serialize(value)
    return {path: data for path, data in out.items() if path.read_bytes() != data}


def apply(root, plan):
    for move in plan["moves"]:
        src, dst = root / move["from"], root / move["to"]
        if src.exists() and dst.exists():
            raise RuntimeError("both %s and %s exist; resolve by hand" % (move["from"], move["to"]))
        if not src.exists():
            if dst.exists():
                continue
            raise RuntimeError("%s vanished and %s is absent" % (move["from"], move["to"]))
        dst.parent.mkdir(parents=True, exist_ok=True)
        if move["tracked"]:
            git(root, "mv", "-k", "--", move["from"], move["to"])
            if src.exists():
                raise RuntimeError("git mv left %s in place" % move["from"])
        else:
            os.replace(src, dst)
    tracked_deletes = [d["path"] for d in plan["deletes"] if d["tracked"] and (root / d["path"]).exists()]
    if tracked_deletes:
        git(root, "rm", "-q", "--", *tracked_deletes)
    for d in plan["deletes"]:
        if not d["tracked"] and (root / d["path"]).exists():
            (root / d["path"]).unlink()
    found = []
    for dirpath, dirs, _ in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        found += [Path(dirpath) / d for d in dirs]
    for here in sorted(found, key=lambda p: len(p.parts), reverse=True):
        if not any(here.iterdir()):
            here.rmdir()
    table = {m["from"]: m["to"] for m in plan["moves"]}
    changed = rewrites(root, table)
    for path, data in changed.items():
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)
    git(root, "add", "-A", "--", "data", "secrets")
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config-dir")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    sys.path.insert(0, str(scripts))
    if args.config_dir:
        os.environ["DEMAND_MINING_CONFIG"] = args.config_dir
    import storage
    root = storage.root()
    workspace = root / WORKSPACE
    saved = workspace / "plan.json"
    if saved.is_file():
        plan, origin = json.loads(saved.read_text(encoding="utf-8")), "saved"
    else:
        plan, origin = make_plan(root), "new"
    print("companion %s; plan %s" % (root, origin))
    groups = {}
    for m in plan["moves"]:
        key = re.sub(r"\d{4}-\d{2}-\d{2}[0-9TZ]*|\d{4,8}", "<d>", re.sub(HEX64, "<h>", m["from"].rsplit("/", 1)[0]))
        dest = re.sub(HEX64, "<h>", m["to"].rsplit("/", 1)[0])
        groups[(key, dest)] = groups.get((key, dest), 0) + 1
    for (key, dest), n in sorted(groups.items()):
        print("  move   %4d  %s/ -> %s/" % (n, key, dest))
    print("  delete %4d  files, %d bytes (%d tracked)" % (
        len(plan["deletes"]), sum(d["bytes"] for d in plan["deletes"]), sum(d["tracked"] for d in plan["deletes"])))
    for rel in plan["unmapped"]:
        print("UNMAPPED: %s" % rel)
    if plan["unmapped"]:
        return 1
    if not args.apply:
        print("dry run; rerun with --apply")
        return 0
    if git(root, "status", "--porcelain", "--untracked-files=no").stdout.strip() and origin == "new":
        print("REFUSED: the companion has uncommitted changes; commit them first")
        return 1
    workspace.mkdir(parents=True, exist_ok=True)
    if origin == "new":
        saved.write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
    changed = apply(root, plan)
    print("rewrote %d run records to companion-relative paths" % len(changed))
    import config_cli
    code = config_cli.main(["migrate", "--apply", "--config-dir", str(root)])
    if code == 0:
        print("after the commit, delete %s" % workspace)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
