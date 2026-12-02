# Private Data and Retention

Read this to see where demand-mining keeps its real data, how to set up, inspect and restore that
store, and what expires on its own. Every companion path, with its purpose, producer, consumer,
retention class and restore rule, is declared in [storage.contract.json](storage.contract.json).
Every setting, its default and first-time setup are in [CONFIG.md](CONFIG.md).

## Where Data Lives

Configuration, secrets and every runtime record live in one PRIVATE companion repository with an
origin, never in this public repository. The `fleet_guards.runtime` resolver selects it from
`--config-dir`, then `DEMAND_MINING_CONFIG`, then a proven sibling `<this repo>-config`.
Configuration sits under the companion's `config/`, runtime state under `pool/`, and temporary
collection material under `data/`.

## Reads Degrade, Writes Fail

An offline preview (`run.py --in candidates.json --dry-run --no-ledger`) works without a companion,
using the defaults in `config.schema.json`. Every writer needs the
selected PRIVATE companion: a plain directory, a path inside this source tree or an explicit invalid
selection stops the run with a message, and nothing falls back to this repository or to another
directory.

## Initialize and Inspect

1. Create the PRIVATE companion repository with an origin.
2. Run `config_cli.py init --config-dir <companion dir>`, add the product as [CONFIG.md](CONFIG.md)
   shows, then `verify_config.py`; it checks the configuration, the run identity, the salt and that
   no declared versioned artifact is Git-ignored.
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
point `DEMAND_MINING_CONFIG` at it or pass `--config-dir`, and clear `DEMAND_MINING_DATA_DIR` or set
it to that companion's `pool/`. In both cases run the doctor and `scheduled.py --preflight` first, and reconcile pending
delivery and checkpoint state before a new collection.
