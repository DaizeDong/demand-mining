#!/usr/bin/env python3
"""Readiness of the selected demand-mining companion: configuration plus the runtime facts it needs.

`config_cli.py doctor` covers the stamp and both schema validations. This doctor adds what the
skill needs beyond a valid configuration: the companion and its DATA outside the source tree, a
loadable product with a valid IANA zone, the pseudonym salt and the privacy coverage, and prints the
layout's companion and machine-local roots. Values are never printed.

Usage: python verify_config.py [--config-dir <companion>]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    ap = argparse.ArgumentParser(description="Readiness of demand-mining's companion.")
    ap.add_argument("--config-dir", default=None, help="the companion root; taken on trust")
    a = ap.parse_args()
    import skill_config
    import storage
    try:
        if a.config_dir:
            os.environ[storage.ENV] = str(a.config_dir)
        root = storage.companion_root()
    except (OSError, ValueError, RuntimeError) as exc:
        print("NOT READY: %s" % exc)
        return 1
    if root is None:
        print("NOT READY: no companion; create an empty PRIVATE repository, clone it, then run "
              "python skills/demand-mining/scripts/config_cli.py init --config-dir <clone>")
        return 1
    print("companion: %s" % root)
    print("local:     %s" % storage.layout().local_root())
    results = []

    def check(name, probe):
        try:
            value = probe()
            ok, detail = value if isinstance(value, tuple) else (bool(value), "")
        except skill_config.ConfigProblem as exc:
            ok, detail = False, str(exc)
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
        results.append((name, ok, detail))
        return ok

    from data_safety import check_destination
    from finalize import logical_identity
    from lib import load_config
    from redact import ensure_stable_salt, privacy_coverage
    check("companion outside the source tree", lambda: check_destination(root))
    loaded = check("configuration loads (stamp, schema, defaults)", load_config)
    if loaded:
        check("selected product and IANA timezone", lambda: logical_identity(load_config()))
        check("discord tap wired (collection and daemon)",
              lambda: (bool(load_config().get("discord")), "the product has no discord group"))
    check("stable pseudonym salt", lambda: (ensure_stable_salt() or True))
    check("companion readable and writable", lambda: os.access(root, os.R_OK | os.W_OK))
    coverage = privacy_coverage()
    for label in ("covered", "uncovered", "unchecked"):
        print("privacy %s: %s" % (label, ", ".join(coverage[label])))
    print("privacy policy: %s" % coverage["policy"])
    for name, ok, detail in results:
        print("  [%s] %s%s" % ("PASS" if ok else "FAIL", name, "  -> %s" % detail if detail and not ok else ""))
    failed = sum(1 for _, ok, _ in results if not ok)
    if failed:
        print("NOT READY: %d check(s) failed" % failed)
        return 1
    print("READY")
    return 0


if __name__ == "__main__":
    sys.exit(main())
