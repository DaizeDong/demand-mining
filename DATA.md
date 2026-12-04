# Private Data and Retention

<!-- generated:languages -->
**English** | [简体中文](DATA_CN.md)
<!-- /generated:languages -->

Read this to see where demand-mining keeps its real data, how to set up, inspect and restore that
store, and what expires on its own. Where each file lives is declared once, as a described tree, in
[layout.json](layout.json); the tree is shown below. Every setting, its default and first-time setup
are in [CONFIG.md](CONFIG.md).

## Where Data Lives

Configuration, secrets and every runtime record live in one PRIVATE companion repository with an
origin, never in this public repository. `fleet_guards.runtime` selects it from `--config-dir`,
then `DEMAND_MINING_CONFIG`, then a proven sibling `<this repo>-config`. Code never names a path: it
asks the layout for an address (`demands`, `run-state`, `binding-eod`) and the tree decides where
that lives.

- `config/` and `secrets/` hold what the owner writes: settings, one file per product, and the HMAC
  salt behind every author pseudonym.
- `data/` holds what the skill writes: the demand pool, one folder per run, one folder per product
  and time zone with the cursors of each kind of run, standalone card events, quarantined
  observations, logs, and `history/`, the records of earlier releases that no code reads.
- The machine-local root (`%LOCALAPPDATA%/skill-local/demand-mining-<id>`) holds what may be lost:
  process locks, corpora from manual collection, optional pseudonym maps and backup scratch.

<!-- generated:layout -->
Generated from `layout.json`. Code asks for an address; the tree decides the path.

- `config/`: owner-written settings, never written by the skill
  - `settings.json` `settings`: Selected product, local time zone, shared ledger and run backup; overrides only (validated by `config.schema.json` document `settings`).
  - `products/{product}.json` `products`: One product per file, named by its slug: collection wiring, ranking policy, taxonomy, delivery, privacy limits and daemon thresholds (validated by `config.schema.json` document `products`).
- `secrets/`: credentials, never printed
  - `pseudonym-salt` `pseudonym-salt`: HMAC salt behind every author pseudonym; restore it with the demand pool that used it (written by the owner; versioned, recovery never-regenerate; secret `pseudonym_salt`).
- `data/`: everything else the skill keeps
  - `demands.jsonl` `demands`: The demand pool: one distilled, redacted demand per line, scoped by product, with pseudonymous authors, evidence, scores and push status (protected).
  - `quarantine/{hold}.json` `quarantine`: Live observations the privacy screen kept holding, redacted, waiting for a person to replay or reject them.
  - `bindings/{binding}/` `bindings`: One folder per product and time zone (a hash of both): where each kind of run stopped.
    - `eod.json` `binding-eod`: The scheduled run in progress or last finished, with its status; the next window starts where it ended.
    - `eod-checkpoint.json` `binding-checkpoint`: Present only while a delivered run's backup is unconfirmed; the next scheduled run finishes it first.
    - `direct.json` `binding-direct`: The last finalization started without the scheduler, with its cutoff and status.
    - `direct-history.json` `binding-direct-history`: Finished direct finalizations by date and input hash, so a replay reuses its receipt.
    - `summary.json` `binding-summary`: The daemon's dashboard summary for the day: body, content hash, send state and receipt.
  - `runs/{run}/` `runs`: One folder per logical run (a hash of its identity): what it collected, decided, delivered and backed up (protected).
    - `handoff.json` `run-handoff`: Collected, classified and grounded candidates handed to the finalizer.
    - `caller.json` `run-caller`: The scheduler's record of the attempt: status, failing stage, privacy coverage, grounding counts and backup result.
    - `batches/{batch}.json` `run-batches`: Finished classification batches, reused when an interrupted run resumes.
    - `plan.json` `run-plan`: The frozen finalization plan: cards, ledger changes, digest and headline.
    - `state.json` `run-state`: Finalizer phase, attempt, plan and manifest hashes, delivery and backup status; paths relative to the companion.
    - `cards.json` `run-cards`: The demand cards of this run.
    - `digest.md` `run-digest`: The full redacted digest: every demand with its fields, scores and evidence.
    - `manifest.json` `run-manifest`: Hashes of the digest, cards and plan the delivery is bound to.
    - `receipt.json` `run-receipt`: Confirmed delivery receipt: message id and content hash.
    - `cursor.json` `run-cursor`: The source window this run consumed, written after delivery.
  - `card-events/{event}/` `card-events`: One folder per standalone card announcement (new or update), so an uncertain send is reconciled, never repeated.
    - `state.json` `card-event-state`: Event identity, content hash, phase and delivery.
    - `receipt.json` `card-event-receipt`: Confirmed delivery receipt of the event.
  - `logs/` `logs`: Diagnostics: daemon output per day, supervisor restarts and the reason of every failed scheduled run.
  - `history/` `history`: Records from earlier releases that no code reads: digests from before runs were bundled, operator worksheets, attribution maps, imported logs and retired notes (written by the importer; protected).
- local, `%LOCALAPPDATA%/skill-local/demand-mining-<id8>/`: losable caches, logs and scratch
  - `locks/` `locks`: Process locks that serialize writers on this machine, one per guarded file or folder.
  - `corpus/` `corpus`: Redacted corpora from manual collection and manual inputs; removed after the product's raw retention days.
  - `pseudo-maps/` `pseudo-maps`: Optional pseudonym maps supplied by hand; removed after the product's pseudonym map retention days.
  - `scratch/` `scratch`: Short-lived working files, such as the isolated Git index of a run backup.

Skeleton: `.companion`, `.skill-config.json`, `README.md`, `.gitignore`, `automation/tasks.local.json`.
<!-- /generated:layout -->

## Reads Degrade, Writes Fail

An offline preview (`run.py --in candidates.json --dry-run --no-ledger`) works without a companion,
using the defaults in `config.schema.json`. Every writer needs the selected PRIVATE companion: a
plain directory, a path inside this source tree or an explicit invalid selection stops the run with
a message, and nothing falls back to this repository or to another directory.

## Initialize and Inspect

1. Create the PRIVATE companion repository with an origin.
2. Run `config_cli.py init --config-dir <companion dir>`, add the product as [CONFIG.md](CONFIG.md)
   shows, then `verify_config.py`; it checks the configuration, the run identity and the salt, and
   prints the companion and machine-local roots.
3. Run `scheduled.py --preflight` to check the collection and delivery dependencies without a model
   call.

To see what is stored, read the companion's Git history: `data/demands.jsonl` is the demand pool and
`data/runs/<run>/` holds each run's handoff, plan, digest, manifest and delivery receipt.

## Retention

The pool keeps distilled, redacted demands with pseudonymous author tokens; raw conversation never
enters it. Only the machine-local temporary trees expire: corpora under `corpus/` after the
product's `privacy /raw_retention_days` (14 by default) and pseudonym maps under `pseudo-maps/`
after `privacy /pseudo_map_retention_days` (7). The scheduled run removes expired files before
collection; `retention.py plan` lists them without removing anything. Nothing in the companion
expires, and deleting a working-tree file there would not remove it from the history. The full
rules are in [reference/privacy.md](skills/demand-mining/reference/privacy.md#retention).

## Restore, Relocate and Upgrade

Restore the companion, its credentials and the shared schedule-reminder ledger before enabling any
writer, and restore the HMAC salt together with the pool that used it. To move to another
companion, point `DEMAND_MINING_CONFIG` at it or pass `--config-dir`, run the doctor and
`scheduled.py --preflight`, and reconcile pending delivery and checkpoint state before a new
collection. `DEMAND_MINING_DATA_DIR` is retired and refused; name the companion root with
`DEMAND_MINING_CONFIG` instead.

A companion written by release 2.x upgrades with
`python skills/demand-mining/config/migrations/0002_layout.py`, which prints the plan, then the
same command with `--apply`, run while the daemon and the scheduled run are paused. It moves every
file to its node, rewrites stored run paths to companion-relative ones, writes the generated
`.gitignore` and stamp, and stages everything; regenerate the companion README, review
`git diff --cached` and commit.
