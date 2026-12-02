# Private Data and Retention

Read this to see where demand-mining keeps its real data, how to set up, inspect and restore that
store, and what expires on its own. Every companion path, with its purpose, producer, consumer,
retention class and restore rule, is declared in [storage.contract.json](storage.contract.json).
Selection, layouts and first-time setup are in
[reference/config.md](skills/demand-mining/reference/config.md).

## Where Data Lives

Configuration, secrets and every runtime record live in one PRIVATE companion repository with an
origin, never in this public repository. The `fleet_guards.runtime` resolver selects it from
`DEMAND_MINING_DATA_DIR`, then `DEMAND_MINING_CONFIG`, then a proven sibling `<this repo>-config`.
Runtime state sits under the companion's `pool/`; temporary collection material sits under `data/`.

## Reads Degrade, Writes Fail

An offline preview (`run.py --in candidates.json --dry-run --no-ledger`) and the read-only helpers
work without a companion, using `DEFAULT_CONFIG` in `scripts/lib.py`. Every writer needs the
selected PRIVATE companion: a plain directory, a path inside this source tree or an explicit invalid
selection stops the run with a message, and nothing falls back to this repository or to another
directory.

## Initialize and Inspect

1. Create the PRIVATE companion repository with an origin.
2. Run `init_config.py --out <companion dir> --product <slug>`, then `verify_config.py`; the doctor
   checks identity, schema and that no declared versioned artifact is Git-ignored.
3. Run `scheduled.py --preflight` to check the collection and delivery dependencies without a model
   call.

To see what is stored, read the companion's Git history: `pool/demands.jsonl` is the canonical
demand pool, `pool/runs/` holds each finalization bundle with its delivery receipt, and
`pool/digests/` holds the redacted digests. `retention.py plan` lists what is due to expire without
removing anything.

## Retention

The pool keeps distilled, redacted demands with pseudonymous author tokens; raw conversation never
enters it. Raw collection under `data/corpus*.json`, `data/raw/` and the chunk directories expires
after 14 days; registered pseudonym maps under `data/pseudo-maps/` after 7 days. The scheduled run
applies this before collection through `retention.py`, which deletes only files that match an exact
SHA256-bound plan. The pool, run receipts, pending checkpoints and the HMAC salt never age out.
Deleting a working-tree file does not remove it from the companion's history. The full rules are in
[reference/privacy.md](skills/demand-mining/reference/privacy.md#retention-commands).

## Restore and Relocate

Restore the companion, its credentials and the shared schedule-reminder ledger before enabling any
writer, and restore the HMAC salt together with the pool that used it. To move to another companion,
point `DEMAND_MINING_CONFIG` at it and clear `DEMAND_MINING_DATA_DIR` or set it to that companion's
`pool/`. In both cases run the doctor and `scheduled.py --preflight` first, and reconcile pending
delivery and checkpoint state before a new collection.
