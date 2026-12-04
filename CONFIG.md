# Configuration

Everything demand-mining reads from its private companion. The schema is [config.schema.json](config.schema.json); the blocks below are generated from it, the layout and the migrations, and the prose around them covers workflows.

To upgrade a companion after a release, run `python skills/demand-mining/scripts/config_cli.py migrate`, read the plan, then rerun it with `--apply` and commit in the companion. The move to schema 2 rearranges the whole companion, so it runs through its module instead: `python skills/demand-mining/config/migrations/0002_layout.py`, then the same with `--apply` (see [DATA.md](DATA.md)).

## First Setup

<!-- generated:config-setup -->
Discovery: `--config-dir`, then `DEMAND_MINING_CONFIG`, then `DEMAND_MINING_DATA_DIR` when it ends in `data`, then a proven sibling `demand-mining-config`.

```bash
python skills/demand-mining/scripts/config_cli.py init --config-dir <private-clone>
python skills/demand-mining/scripts/config_cli.py set settings /product <value>
python skills/demand-mining/scripts/config_cli.py doctor
```
<!-- /generated:config-setup -->

Create the PRIVATE companion repository with an origin first; `init` refuses a root it was not
named explicitly. Then add the product: its slug is the file name and becomes the `product_id` of
every card, run and receipt.

```bash
python skills/demand-mining/scripts/config_cli.py set products:<slug> /display_name <value>
python skills/demand-mining/scripts/config_cli.py set settings /timezone <IANA zone>
python skills/demand-mining/scripts/verify_config.py --config-dir <private-clone>
python skills/demand-mining/scripts/scheduled.py --preflight --config-dir <private-clone>
```

Each capability needs a little more than a valid configuration:

- **Every real run** needs `settings /product` naming an existing product file, and a valid IANA
  `settings /timezone` (UTC by default).
- **Scheduled delivery and dedup** need `settings /ledger/db_path` (or `SCHEDULE_DB_PATH`) naming an
  existing, nonempty PRIVATE schedule-reminder store. Initialize it with schedule-reminder first.
- **Discord collection and the daemon** need the product's `discord` group, whose `token_ref` is a
  vault reference resolved by the credvault package, and the bot's Message Content Intent. Write the
  channel list with `set products:<slug> /discord/channels '[{"id": "...", "name": "..."}]'`.
- **Stable pseudonyms** need the `pseudonym_salt` secret. Generate it once at setup; never during
  recovery, because a new salt changes every stored author identity.

`verify_config.py` adds the skill's own readiness checks to `config_cli.py doctor`: destinations
outside the source tree, the run identity, the salt, privacy coverage and the companion ignore
policy. `scheduled.py --preflight` checks collection and delivery dependencies without a model call.

## Switching and Restoring

Point `DEMAND_MINING_CONFIG` at another companion, or pass `--config-dir`; each companion is
self-contained, and `DEMAND_MINING_PRODUCT` selects another product inside one companion for a run.
Before relying on a switch, run `verify_config.py --config-dir <each>`.

To restore, bring back the companion repository, the vault record behind `token_ref` and the shared
ledger before enabling any writer, and restore the salt together with the pool that used it. Then
run the doctor and `scheduled.py --preflight`, and reconcile pending delivery and checkpoint state
before a new collection.

An offline preview (`run.py --in candidates.json --dry-run --no-ledger`) runs on the schema
defaults when no companion exists; it writes and delivers nothing.

## Documents

<!-- generated:config-documents -->
| Document | Path | Shape | Activity |
|---|---|---|---|
| `settings` | `config/settings.json` | single | always active |
| `products` | `config/products/*.json` | collection, one file per item | always active |
<!-- /generated:config-documents -->

## Fields

<!-- generated:config-fields -->
### `settings`

| Pointer | Type | Default | Scope | Override | Description |
|---|---|---|---|---|---|
| `/product` | string | required | per-user | `DEMAND_MINING_PRODUCT` | Slug of the product to run; it names a file config/products/<slug>.json. |
| `/timezone` | string | `"UTC"` | per-user | `DEMAND_MINING_TIMEZONE` | IANA zone that defines the local day of a run, the digest date and the daily summary hour. |
| `/ledger` | group | always active | | | The shared schedule-reminder store that owns idempotency, delivery and the watermark. |
| `/ledger/db_path` | string or null | `null` | per-machine | `SCHEDULE_DB_PATH` | Existing, nonempty PRIVATE schedule-reminder database; null leaves scheduled runs without a ledger, and they stop at the ledger stage. Path: external. |
| `/backup` | group | always active | | | The companion snapshot taken after a scheduled run. |
| `/backup/enabled` | boolean | `true` | per-machine |  | Commit the companion after each scheduled run. |

- `/product`: Synthetic example: `"acmecorp"`.
- `/timezone`: The product and the zone together form the run identity, so changing either starts a new identity for receipts and the daily summary marker. Synthetic example: `"Europe/Paris"`.
- `/ledger/db_path`: demand-mining never creates this store; initialize it with schedule-reminder first. Synthetic example: `"/srv/acmecorp/reminders.db"`.

### `products`

Each file `config/products/*.json` is one item; the file name is its key.

| Pointer | Type | Default | Scope | Override | Description |
|---|---|---|---|---|---|
| `/display_name` | string | required | shared |  | Product name used in classifier prompts and replies. |
| `/discord` | group | off while absent | | | The Discord live tap and scheduled collection; off while absent, and collection then stops with an initialization hint. |
| `/discord/guild` | string | required | shared |  | Discord server (guild) id the bot serves. |
| `/discord/channels` | array of object | required | shared |  | Channels read by pull_discord.py and the daemon. |
| `/discord/channels/*/id` | string | required | shared |  | Discord channel id. |
| `/discord/channels/*/name` | string | required | shared |  | Channel name used as the evidence source label. |
| `/discord/token_ref` | string | required | shared |  | Vault reference cv://<record>/<credential> to the bot token; resolved by the credvault package at use, never stored here. |
| `/discord/display_channel` | string or null | `null` | shared |  | Admin channel for the live dashboard and the daily summary; null falls back to the DEMAND_DISPLAY_CHANNEL variable, and with neither the dashboard is off. |
| `/scoring` | group | always active | | | Ranking policy: RICE, Opportunity, WSJF, Kano, distinct-author intensity, dedup and the push and archive floors. Every value has a default; set only what you change. |
| `/scoring/rice_weights` | group | always active | | | Multipliers applied to each RICE factor before the score is computed. |
| `/scoring/rice_weights/reach` | number | `1.0` | shared |  | Multiplier on the RICE reach factor. |
| `/scoring/rice_weights/impact` | number | `1.0` | shared |  | Multiplier on the RICE impact factor. |
| `/scoring/rice_weights/confidence` | number | `1.0` | shared |  | Multiplier on the RICE confidence factor. |
| `/scoring/rice_weights/effort` | number | `1.0` | shared |  | Multiplier on the RICE effort factor. |
| `/scoring/impact_anchors` | group | always active | | | The anchored Impact scale (Intercom): the model picks a label, never a number. |
| `/scoring/impact_anchors/massive` | number | `3.0` | shared |  | Impact value of the massive label. |
| `/scoring/impact_anchors/high` | number | `2.0` | shared |  | Impact value of the high label. |
| `/scoring/impact_anchors/medium` | number | `1.0` | shared |  | Impact value of the medium label. |
| `/scoring/impact_anchors/low` | number | `0.5` | shared |  | Impact value of the low label. |
| `/scoring/impact_anchors/minimal` | number | `0.25` | shared |  | Impact value of the minimal label. |
| `/scoring/confidence_map` | group | always active | | | Confidence bands, chosen mechanically from source tier and cross-validation count. |
| `/scoring/confidence_map/internal_explicit_multi` | number | `1.0` | shared |  | Confidence of the internal_explicit_multi band. |
| `/scoring/confidence_map/internal_cluster_3plus` | number | `0.8` | shared |  | Confidence of the internal_cluster_3plus band. |
| `/scoring/confidence_map/cross_validated_multi` | number | `0.8` | shared |  | Confidence of the cross_validated_multi band. |
| `/scoring/confidence_map/single_implicit_or_external` | number | `0.5` | shared |  | Confidence of the single_implicit_or_external band. |
| `/scoring/confidence_map/unverified_frontier` | number | `0.3` | shared |  | Confidence of the unverified_frontier band. |
| `/scoring/min_independent_sources` | integer | `2` | shared |  | Independent origins a demand needs before the gate admits it as corroborated. |
| `/scoring/effort_min` | number | `0.5` | shared |  | Floor (person-weeks) that Effort is clamped to, so a tiny estimate cannot explode RICE. |
| `/scoring/effort_tbd_default` | number | `2.0` | shared |  | Neutral Effort (person-weeks) used while nobody has estimated it. |
| `/scoring/rice_half_score` | number | `6.0` | shared |  | Raw RICE value that maps to 50 on the 0-100 final score. |
| `/scoring/opportunity_importance_max` | number | `10.0` | shared |  | Top of the anchored Importance scale in the Opportunity (ODI) score. |
| `/scoring/opportunity_satisfaction_max` | number | `10.0` | shared |  | Top of the anchored Satisfaction scale in the Opportunity (ODI) score. |
| `/scoring/opportunity_high` | number | `10.0` | shared |  | Opportunity score at or above which demand counts as high in the tier matrix and the Big-bet pool. |
| `/scoring/wsjf_high` | number | `3.0` | shared |  | WSJF urgency at or above which a demand counts as urgent in the tier matrix. |
| `/scoring/quickwin_effort_max` | number | `3.0` | shared |  | Largest Effort (person-weeks) a demand may have to land in the Quick-win pool. |
| `/scoring/time_criticality_anchors` | group | always active | | | WSJF Time Criticality anchors (Fibonacci). |
| `/scoring/time_criticality_anchors/competitor_shipped` | integer | `13` | shared |  | Time Criticality when the case is competitor shipped. |
| `/scoring/time_criticality_anchors/competitor_building` | integer | `8` | shared |  | Time Criticality when the case is competitor building. |
| `/scoring/time_criticality_anchors/time_preference` | integer | `3` | shared |  | Time Criticality when the case is time preference. |
| `/scoring/time_criticality_anchors/no_deadline` | integer | `1` | shared |  | Time Criticality when the case is no deadline. |
| `/scoring/kano_must_be_to_tier0` | boolean | `true` | shared |  | Send a missing or broken must-be (Kano) demand straight to Tier 0, whatever its score. |
| `/scoring/urgency_score` | group | always active | | | Per-author need weight by stated urgency; summed over distinct authors only. |
| `/scoring/urgency_score/should` | integer | `1` | shared |  | Weight of a should-level mention. |
| `/scoring/urgency_score/need` | integer | `2` | shared |  | Weight of a need-level mention. |
| `/scoring/urgency_score/blocking` | integer | `3` | shared |  | Weight of a blocking-level mention. |
| `/scoring/segment_score` | group | always active | | | Per-author need weight by customer segment; summed over distinct authors only. |
| `/scoring/segment_score/free` | integer | `1` | shared |  | Weight of a free-segment author. |
| `/scoring/segment_score/pro` | integer | `2` | shared |  | Weight of a pro-segment author. |
| `/scoring/segment_score/team` | integer | `3` | shared |  | Weight of a team-segment author. |
| `/scoring/segment_score/enterprise` | integer | `4` | shared |  | Weight of a enterprise-segment author. |
| `/scoring/dedup_cosine_threshold` | number | `0.83` | shared |  | Cosine similarity at or above which two demands merge automatically. |
| `/scoring/dedup_simhash_hamming` | integer | `3` | shared |  | Largest SimHash Hamming distance that still counts as the same demand. |
| `/scoring/candidate_merge_band` | array of number | `[0.78, 0.83]` | shared |  | Low and high cosine bounds of the review band: pairs inside it are held for a human, never auto-merged. |
| `/scoring/min_score_to_archive` | number | `40` | shared |  | Final score (0-100) a card needs to enter the archived digest. |
| `/scoring/min_score_to_push` | number | `70` | shared |  | Final score (0-100) a card needs to be pushed in the daily headlines. |
| `/scoring/resurface_score_jump` | number | `15` | shared |  | Final-score increase that re-surfaces an already pushed demand. |
| `/scoring/resurface_velocity_jump` | number | `5.0` | shared |  | Velocity increase that re-surfaces an already pushed demand. |
| `/scoring/samples_cap` | integer | `30` | shared |  | Evidence samples kept per demand in the pool. |
| `/scoring/weight_regression` | group | always active | | | Limits a proposed change of RICE weights must stay within before it is accepted. |
| `/scoring/weight_regression/max_tau` | number | `0.25` | shared |  | Largest Kendall-tau rank drift accepted for a weight change. |
| `/scoring/weight_regression/max_push_churn_frac` | number | `0.2` | shared |  | Largest share of pushed cards a weight change may swap. |
| `/scoring/weight_regression/catastrophic_tau` | number | `0.6` | shared |  | Rank drift that marks a weight change catastrophic. |
| `/scoring/weight_regression/catastrophic_churn_frac` | number | `0.5` | shared |  | Push churn that marks a weight change catastrophic. |
| `/taxonomy` | array of object | `[{"id": "onboarding", "label": "Onboarding / activation", "weight": 1.0, "keywords": ["onboard", "setup", "getting started", "first time", "signup", "tutorial", "\u65b0\u624b", "\u4e0a\u624b", "\u6ce8\u518c"], "enabled": true}, {"id": "core-workflow", "label": "Core workflow", "weight": 1.1, "keywords": ["workflow", "flow", "step", "process", "main", "core", "\u6d41\u7a0b"], "enabled": true}, {"id": "integrations", "label": "Integrations / API", "weight": 1.0, "keywords": ["integration", "api", "webhook", "connect", "import", "export", "sync", "zapier", "\u96c6\u6210", "\u5bf9\u63a5"], "enabled": true}, {"id": "performance", "label": "Performance / reliability", "weight": 1.1, "keywords": ["slow", "lag", "crash", "error", "timeout", "down", "fail", "bug", "\u5361", "\u5d29", "\u62a5\u9519"], "enabled": true}, {"id": "pricing-plans", "label": "Pricing / plans", "weight": 1.0, "keywords": ["price", "pricing", "plan", "cost", "expensive", "free tier", "quota", "limit", "\u8d35", "\u6536\u8d39", "\u5957\u9910"], "enabled": true}, {"id": "ui-ux", "label": "UI / UX", "weight": 0.9, "keywords": ["ui", "ux", "design", "confusing", "hard to find", "layout", "dark mode", "\u754c\u9762", "\u96be\u7528"], "enabled": true}, {"id": "mobile", "label": "Mobile / cross-platform", "weight": 0.9, "keywords": ["mobile", "ios", "android", "app", "tablet", "\u624b\u673a"], "enabled": true}, {"id": "other", "label": "Other / uncategorized", "weight": 0.8, "keywords": [], "enabled": true}]` | shared |  | Demand tracks used to cluster cards; the whole list replaces the default. |
| `/taxonomy/*/id` | string | required | shared |  | Stable track id stored on every card; 'other' is the fallback when no track matches. |
| `/taxonomy/*/label` | string | required | shared |  | Name shown in digests. |
| `/taxonomy/*/weight` | number | `1.0` | shared |  | Tie-breaker between tracks with the same keyword hits; not a score multiplier. |
| `/taxonomy/*/keywords` | array of string | `[]` | shared |  | Lowercase keywords whose hits choose this track for a demand. |
| `/taxonomy/*/enabled` | boolean | `true` | shared |  | Whether the track is offered at all. |
| `/push` | group | always active | | | Daily headline delivery. |
| `/push/max_per_day` | integer | `5` | shared |  | Most demands in the one daily headlines message. |
| `/privacy` | group | always active | | | Retention of raw and pseudonym-map material in the companion. |
| `/privacy/raw_retention_days` | integer | `14` | shared |  | Days temporary raw collection files are kept before retention removes them. |
| `/privacy/pseudo_map_retention_days` | integer | `7` | shared |  | Days optional pseudonym maps are kept before retention removes them. |
| `/live` | group | always active | | | The always-on daemon. |
| `/live/high_confidence` | number | `0.7` | shared |  | Classifier confidence at or above which a live message becomes a demand at once. |
| `/live/low_confidence` | number | `0.4` | shared |  | Classifier confidence below which a live message is dropped as not a demand. |
| `/live/summary_hour` | integer | `3` | shared |  | Local hour (settings /timezone) after which the daemon posts the daily summary. |
| `/competitors` | array of object | `[]` | shared |  | Competitor watchlist for an explicitly requested Lane 3 investigation (reference/delegation.md); keep it to ten or fewer. |
| `/competitors/*/name` | string | required | shared |  | Competitor or product name used in research queries. |
| `/competitors/*/url` | string | `""` | shared |  | Homepage or changelog URL; empty when unknown. |
| `/competitors/*/how_competes` | string | `""` | shared |  | One line on where it overlaps with the product. |

- `/display_name`: Synthetic example: `"AcmeCorp"`.
- `/discord/guild`: Synthetic example: `"100000000000000000"`.
- `/discord/channels/*/id`: Synthetic example: `"100000000000000001"`.
- `/discord/channels/*/name`: Synthetic example: `"general"`.
- `/discord/token_ref`: The bot needs the Message Content Intent. This field names where the token lives, never the token itself; an unresolved reference stops pull_discord.py and demand_bot.py with a value-free message. Synthetic example: `"cv://example-record/bot_token"`.
- `/discord/display_channel`: Synthetic example: `"100000000000000002"`.
- `/taxonomy`: Keyword hits pick a track; ties go to the higher weight, then to list order. Keep an `other` track as the catch-all.
- `/taxonomy/*/id`: Synthetic example: `"onboarding"`.
- `/taxonomy/*/label`: Synthetic example: `"Onboarding / activation"`.
- `/competitors/*/name`: Synthetic example: `"AcmeCorp"`.
- `/competitors/*/url`: Synthetic example: `"https://example.com"`.
<!-- /generated:config-fields -->

## Assets

<!-- generated:config-assets -->
No assets are declared.
<!-- /generated:config-assets -->

## Secrets

<!-- generated:config-secrets -->
Resolved only inside a run, first present source first; never printed.

| Secret | Sources in Order | Description |
|---|---|---|
| `pseudonym_salt` | `env:DEMAND_MINING_PSEUDONYM_SALT`, `node:pseudonym-salt` | HMAC salt behind every author pseudonym; restore the original with the pool, never regenerate it during recovery |
<!-- /generated:config-secrets -->

## Environment

<!-- generated:config-env -->
| Variable | Type | Description |
|---|---|---|
| `DEMAND_MINING_NOW` | string | ISO-8601 instant that freezes the clock for replay and dry runs. |
| `SCHEDULE_NOW` | string | Shared frozen clock, read when DEMAND_MINING_NOW is unset. |
| `DEMAND_MINING_DRYRUN` | string | When set, delivery prints instead of sending; 1 also allows an ephemeral pseudonym salt. |
| `DEMAND_MINING_RELAY_CMD` | string | Delivery command as a JSON list or shell string; it receives the message as its last argument. |
| `SCHEDULE_RELAY_PY` | string | schedule-reminder relay script used when DEMAND_MINING_RELAY_CMD is unset. |
| `DEMAND_MINING_REMINDER_CMD` | string | schedule-reminder CLI as a JSON list or shell string; defaults to the installed skill's reminder.py. |
| `DEMAND_DISPLAY_CHANNEL` | string | Dashboard channel id used when the product sets no discord /display_channel. |
| `CLAUDE_MACHINE_ROLE` | string | primary or secondary, read from the process and the user environment; a secondary machine causes no outside side effects. |
| `CLAUDE_MACHINE_ID` | string | This machine's fixed id, naming its lane in per-machine paths; unset raises instead of defaulting. |
<!-- /generated:config-env -->

## Versions

<!-- generated:config-versions -->
- Schema 1 (transform): Adopt config.schema.json: registry.json and products/<slug>/*.json become config/settings.json and config/products/<slug>.json with overrides only; the flat layout, tracking.json and fields no code reads are retired, and timezone plus four scoring knobs gain defaults.
- Schema 2 (layout): Adopt layout.json: the companion follows one tree designed from the skill. The pool, run bundles (scheduler and finalizer parts in one folder per run), product-zone bindings, card events, quarantine and logs move under data/; records of earlier releases (old digests, operator worksheets, imported logs, runbooks) move to data/history/; locks, corpora, pseudonym maps and backup indexes leave the companion for the machine-local root; stored run paths become companion-relative; the salt file is renamed; retention control files are retired; the product slug must be lowercase; DEMAND_MINING_DATA_DIR is retired for DEMAND_MINING_CONFIG. Run the module (it calls config_cli migrate --apply itself): python skills/demand-mining/config/migrations/0002_layout.py [--apply].
<!-- /generated:config-versions -->
