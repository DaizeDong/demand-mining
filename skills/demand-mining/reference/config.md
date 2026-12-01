# Configuration and the Private Companion

Load this when setting up, restoring or switching the companion, or when tuning a product's policy.

Every tunable (RICE weights, thresholds, Kano map, taxonomy, push limits, retention) and every
secret (pseudonym HMAC salt, Discord credentials) lives in a separate PRIVATE companion
repository, never in this public repository. `config.contract.json` declares the selection order,
required fields, initializer and doctor. `storage.contract.json` declares every companion path,
its owner and its retention.

## Companion selection

The installed `fleet_guards.runtime` resolver checks `DEMAND_MINING_DATA_DIR`, then
`DEMAND_MINING_CONFIG`, then a proven sibling companion (`<this repo>-config` beside the checkout).
There is no home-directory or XDG location and no fallback into this repository. Settings and
DATA share the selection: runtime state lives at `<companion>/pool`, and `DEMAND_MINING_DATA_DIR`
must name that exact directory. An explicit invalid selection fails instead of falling through.
`--config-dir` on the doctor selects one companion in isolation from inherited selectors.

When Git configuration cannot establish convention-based discovery, a `.companion` file holding the
single line `demand-mining` identifies the companion. It never replaces the destination checks in
[the runtime contract](runtime-contract.md#configuration-and-data).

## Layouts

**Per-product**: the root holds `registry.json` (`schema_version`, `skill`, `products[].slug`), and
each product has `products/<slug>/priority.json` and an optional `taxonomy.json`. An optional
`competitors.json` lists competitors for explicitly requested manual research.
`DEMAND_MINING_PRODUCT` selects a registered slug; without it the first registered product is used.
A missing selected directory is an error and never skips to another product.

**Flat**: one product's `priority.json` (or `watchlist.json`) and optional `taxonomy.json` sit at
the companion root, with no registry.

`priority.json` deep-merges over `DEFAULT_CONFIG` in `scripts/lib.py`, which is the authoritative
list of tunables and their defaults. Offline helpers can use `DEFAULT_CONFIG` with no companion.

## Required Fields per Capability

- **Every real run**: a nonempty `product_id` and an IANA `timezone`. The initializer writes the
  product slug and `UTC`; review both.
- **Scheduled delivery and dedup**: `SCHEDULE_DB_PATH` or `ledger.db_path` naming an existing,
  nonempty PRIVATE schedule-reminder store. Initialize it with schedule-reminder first; demand-mining
  never creates one.
- **Standalone `push_card.py` delivery**: the configured product identity only; its state lives in
  `pool/card-deliveries/`.
- **Discord collection**: the product's `discord_channels` and `discord_token_ref`, a
  `cv://<record>/<credential>` reference resolved through the credvault package when the token is
  needed (no file holds it), and the Message Content Intent. An unresolved reference stops
  `pull_discord.py` and `demand_bot.py` with a value-free message.
- **Stable pseudonyms**: the HMAC salt from `DEMAND_MINING_PSEUDONYM_SALT` or the companion's
  `secrets/pseudonym_hmac_salt`.

The doctor checks identity, schema and the companion ignore policy (no declared versioned artifact
may be ignored by Git). `scheduled.py --preflight` checks the selected collection and delivery
dependencies without a model call.

## Secrets

The template defaults to Mode B: credential files are Git-ignored and need a separate protected
backup. A selected Mode A versions credentials in the PRIVATE companion's history. Declare the mode
as `Active storage mode` in `secrets/README.md`; the runtime refuses a companion that declares none.
The HMAC salt is tracked in the companion's history under either mode, because it cannot be
regenerated without changing every stored author identity. No mode allows credentials in public
source or printed output.

## First-Time Setup

Create the PRIVATE companion repository with an origin first; a plain directory is refused.

```bash
python skills/demand-mining/scripts/init_config.py --out <companion dir> --product <slug>
export DEMAND_MINING_CONFIG=<companion dir>   # not needed for a sibling companion
python skills/demand-mining/scripts/verify_config.py
python skills/demand-mining/scripts/scheduled.py --preflight
```

## Switching Configurations

Point `DEMAND_MINING_CONFIG` at another companion and clear `DEMAND_MINING_DATA_DIR` or set it to
that companion's `pool/`. Each companion is self-contained. Before relying on a switch, run
`verify_config.py --config-dir <each>`; both must report READY.

## Restore

Restore the companion repository, the selected credentials and the shared ledger before enabling
any writer, and confirm the companion is PRIVATE. Restore the HMAC salt together with the pool that
used it. Then run the doctor and `scheduled.py --preflight`, and reconcile pending delivery and
checkpoint state before a new collection. An old receipt does not establish a current delivery.

## Replay Clock

`lib.now_utc()` honors `DEMAND_MINING_NOW` or `SCHEDULE_NOW` (ISO-8601) for deterministic replay.
It is an environment override, not a config field.
