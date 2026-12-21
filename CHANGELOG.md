# Changelog

## [3.1.1] - 2026-12-21

- Route X brand mention queries through market-intel.

## [3.1.0] - 2026-12-06

- Install demand-mining through its own Claude Code marketplace. The English and Chinese discovery text describes daily Discord feedback mining and RICE prioritization.
- Compare three feedback and prioritization skills by input and output. Both READMEs include the verified offline preview setup and the access requirements for live collection.

## [3.0.2] - 2026-12-04

### Fixed

- Refreshed the vendored config loader and CLI from skill-smith v4.2.1: `config_cli.py migrate` accepts a `*` pattern in the last segment of a `data_moves` source, and the loader marks nodes under a pinned data node so a pinned config document passes the config check.

## [3.0.1] - 2026-12-04

### Fixed
- `DEMAND_MINING_DATA_DIR` is refused with a rename instruction to `DEMAND_MINING_CONFIG`, as schema 2 requires; the vendored `skill_config.py` no longer honours it.

### Added
- `config_cli.py migrate --inventory-local` records this machine's untracked companion and machine-local files (path, size, sha256, never values) in `.git/skill-migrate/`; `--apply` also writes `plan.json`, pre-images and a progress log there; `--apply --local-only` moves the recorded files after another machine pulls a migrated companion; `--finish` deletes the workspace.

## [3.0.0] - 2026-12-04

### Changed
- Storage is one tree, `layout.json`, designed from what the skill does, with a description on every node; it replaces `storage.contract.json`. Code asks `scripts/storage.py` for an address (`demands`, `run-state`, `binding-eod`) and `fleet_guards.runtime.layout` decides the path. DATA.md shows the tree and now has a Chinese copy, DATA_CN.md.
- The companion holds `config/`, `secrets/` and `data/`: the demand pool, one folder per run holding every part of it (handoff, scheduler record, classification batches, plan, state, cards, digest, manifest, receipt, cursor), one folder per product and time zone with the cursors of the scheduled run, direct runs and the daemon's daily summary, standalone card events, quarantine, logs, and `history/` for records of earlier releases.
- Process locks, manual corpora, pseudonym maps and backup indexes live in the machine-local root `%LOCALAPPDATA%/skill-local/demand-mining-<id>`, outside every repository. Atomic writes stage in a sibling `*.tmp` file.
- Paths stored in run records are relative to the companion root.
- Retention expires only the machine-local `corpus` and `pseudo-maps` trees, by modification time, with `retention.py plan|expire`; the plan, receipt and registry files and their locks are gone.
- `pull_discord.py --out NAME` writes into the local corpus tree. `run.py --archive-dir` and the `archive_dir` argument are removed.
- The product slug must be lowercase (`settings /product`).

### Migration
- Pause DemandMiningDaemon and DemandMiningEOD, commit pending companion changes, then run `python skills/demand-mining/config/migrations/0002_layout.py` to read the plan and the same with `--apply`. It moves every file to its node, rewrites stored run paths and manifest hashes, writes the generated `.gitignore` and stamp (schema 2) and stages everything. Regenerate the companion README with skill-smith's `companion_readme.py`, review `git diff --cached`, commit, and reinstall the tasks (their health artifacts moved to `data/`).
- `DEMAND_MINING_DATA_DIR` is retired and refused; set `DEMAND_MINING_CONFIG` to the companion root.

### Removed
- `storage.contract.json`, `config_paths.py`, `companion_ignores.py`, `retention_remove.ps1` and the doctor's ignore-policy check (the companion `.gitignore` is generated from the layout).

## [2.0.1] - 2026-12-02

### Changed
- Documentation: README.md now has a full Simplified Chinese copy, README_CN.md, and both carry a language switcher under the title. The creator language is recorded as `creator_language` in `.skill-profile.json`; the switcher, install command, documentation list and badges are rendered for both languages.
- Configuration: `config.schema.json` and CONFIG.md declare the environment variables `CLAUDE_MACHINE_ROLE` and `CLAUDE_MACHINE_ID` the code already reads. No settings change and no migration is needed.

## [2.0.0] - 2026-12-02

### Changed
- Configuration is defined in `config.schema.json` (config schema 1): every setting the code reads, with its type, default, scope and override. A companion holds `config/settings.json` (selected product, zone, ledger, backup) and one `config/products/<slug>.json` per product (Discord wiring, scoring, taxonomy, delivery, retention, daemon thresholds, competitors), overrides only.
- `lib.load_config()` uses the generated loader `skill_config.py`: it checks the companion stamp, validates both documents and fills defaults. Without a companion only the offline preview (`run.py --dry-run --no-ledger`) runs, on schema defaults.
- `timezone` defaults to UTC, and `rice_half_score`, `opportunity_high`, `wsjf_high` and `quickwin_effort_max` have schema defaults equal to their former code fallbacks.
- Owner commands live in `config_cli.py` (`init`, `set`, `unset`, `show`, `doctor`, `migrate`); `verify_config.py` adds the skill's runtime readiness checks. A scheduled run whose configuration does not load exits 75 and writes nothing.
- Documentation: CONFIG.md is generated from the schema and lists every field; README badges are generated and show the version and config schema.

### Migration
- Run `python skills/demand-mining/scripts/config_cli.py migrate`, read the plan, then `migrate --apply --previous-release v1.0.1` and commit in the companion. Transition 0 to 1 converts `registry.json` and `products/<slug>/*.json` (or the flat layout) and retires `tracking.json`, `product.json` context, delegation settings and unread scoring keys; values equal to their defaults are not copied.

### Removed
- `init_config.py`, `config.contract.json`, `reference/config.md`, the flat companion layout, the `live.summary_hour_utc` alias and the `Active storage mode` declaration check.

## [1.0.1] - 2026-12-02

### Changed
- SKILL.md states its invariants as short imperatives, including completion only on a confirmed delivery receipt, and links PHILOSOPHY.md for the reasons.
- Documentation: PHILOSOPHY.md, ROADMAP.md and the README_CN card are back, refreshed to current behavior; README links them.

## [1.0.0] - 2026-12-01

Changes since `c610773`; earlier history is in git.

### Changed
- The config initializer and doctor live in the skill: `skills/demand-mining/scripts/init_config.py` and `verify_config.py` replace the root `scripts/` copies.
- Companion selection uses the installed `fleet_guards.runtime` resolver: `DEMAND_MINING_DATA_DIR`, then `DEMAND_MINING_CONFIG`, then a proven sibling. The `DEMAND_MINING_CONFIG_DIR` alias is removed, and a companion whose `secrets/README.md` declares no `Active storage mode` is refused.
- Writes are admitted by path checks only: the destination must sit in a separate Git worktree outside this repository, with no traversal, link or hardlink. There is still no in-repo fallback.
- Live classification is one llmcall pass; the second-model audit of borderline verdicts is removed. Scheduled classification batches get a 360 s llmcall budget.
- Either machine can change a demand's status with `demand_pool.py set-status`, committed locally in the companion. A backup push rejected by the other machine's change merges the pool row by row and pushes again.
- Live pool writes store already-redacted rows as given; redaction runs where text leaves the machine.
- Scheduled runs wait up to 10 minutes for the retention activity lock and 5 minutes for daemon business locks, deferring retention (`business_lock_busy`) instead of failing.
- Standalone card sends require a stable card identity; confirmed retries reuse their receipt and ambiguous sends wait for reconciliation.
- Documentation: configuration and recovery rules live in `reference/config.md` and `reference/runtime-contract.md`; PHILOSOPHY, ROADMAP, CONFIG, DATA, CONTRIBUTING and README_CN are removed, and the README follows the skill-smith layout.

### Fixed
- One privacy-held Discord message no longer fails the scheduled EOD; it is left out and counted as `privacy_held`.
- A missing or empty Discord token file stops the bot and the tap with a message naming the credvault command, instead of a bare `FileNotFoundError`.
- Every scheduled EOD failure is recorded in `pool/logs/eod-failures.log`, or outside the repository when the companion refuses the write.
- The daemon supervisor restarts the daemon after a refused log write instead of exiting, and records every fatal exit.
- The doctor reports declared versioned artifacts that the companion's ignore rules would hide.
- An ungrounded quote drops that quote or candidate instead of the whole day, and agent failures carry an enum category.
- Both tasks run with the repository as their working directory, and the EOD health check reads `pool/runs/`.
- The SKILL.md description is a quoted YAML string, so strict frontmatter parsers accept it.

## [0.7.1] - 2026-08-06
### Fixed
- **The scheduled EOD run silently produced nothing for two days while exiting 0.** `wrapper.ps1` now
  passes `-NoCodex` to the agent runner. The runner had gained a codex transport at the head of its
  chain, and codex runs as `codex exec -s workspace-write`, a sandbox that denies both outbound
  network and writes outside the working directory. This EOD needs both: it reads Discord and writes
  `demand-mining-config/pool` plus the schedule-reminder sqlite ledger. The agent correctly refused
  to fake a delivery, reported `WinError 10061` for Discord and `OperationalError` for the ledger,
  staged the digest into `%TEMP%\demand-mining-staging`, and returned 0. An exit code of 0 with no
  digest is invisible to any exit-code check; only the task-health artifact-freshness gate caught it,
  at 48h stale. claude-direct runs under the wrapper's own permissions, which is what the skill needs.
  Note for anyone re-enabling codex here: the runner forwards `-ExtraArgs` only on its claude branch,
  so tool-permission flags do not reach codex at all.

## [0.7.0] - 2026-07-19
### Added
- **Context-aware @/DM handling.** A bare "check this" used to get a generic reply because the bot
  only saw the single message. Now `_gather_context` reads the surrounding subject, the thread/forum
  post title + opening message, the replied-to message (`m.reference`), and recent human chat, and
  feeds it to BOTH the reply and the demand classifier. Every piece is redacted + author-pseudonymized
  BEFORE it reaches an LLM or the pool. Best-effort per source (any API error is skipped, never breaks
  the reply). `tests/test_context.py` covers thread/reply/history reading, PII redaction, and error
  survival. Verified against a real forum scenario: reply went from "I'm missing the surrounding
  message" to naming the exact issue (lorebook retrieval failing after 20 messages in SillyTavern).
### Fixed
- **Privacy: the channel label is now redacted too.** A forum/thread `.name` is a user-authored title
  that can hold an email or handle; it flowed unredacted into the classifier prompt and the pool
  evidence source (an adversarial review caught it, the identical value was already redacted in
  `_gather_context`). Guarded by a regression test.

## [0.6.0] - 2026-07-19
### Changed
- **Admin channel is now an append-only activity log + one daily summary, not a constantly edited
  backlog embed.** The old model edited a single pinned embed every few minutes; when a user @/DMed
  the bot in that channel, the next refresh edited the REPLY into the backlog and the reply vanished.
  Now: the bot APPENDS a short line in real time (`Replied to user X`, `New demand: "..."`), never
  editing a prior message, and posts ONE full summary per day at `live.summary_hour_utc` (today's
  demands + the all-time backlog), date-gated by a marker file so restarts never double-post.
- **All admin-channel text is English** (the community language), not Chinese.
### Fixed
- A user reply in the admin channel can no longer be clobbered by the summary (the edit-in-place path
  is gone). `tests/test_bot_modes.py` guards that the summary is English and dash-free.

## [0.5.0] - 2026-07-18
### Added
- **Adaptive self-refine classification chain.** A single headless judgment cannot be course-corrected
  by a human, so classification now iterates: codex drafts the verdicts, then a DIFFERENT model (cc,
  cross-model for independence, not self-critique) audits and revises. The loop runs ONLY while a
  verdict sits in the ambiguous confidence band and stops the instant the audit stops changing
  substance, capped at `live.classify_rounds` (default 2). Depth is data-driven: a clear batch costs
  one pass, an ambiguous one earns extra scrutiny. Replies stay one-shot on purpose (low-stakes ack,
  latency-sensitive). `tests/test_classify_refine.py` covers the band logic, convergence, and cap.
### Fixed
- **@/DM reply is sent BEFORE the demand analysis**, not after. The pooling classification can now
  take a couple of rounds; sending the reply first means the user is never left waiting on it.

## [0.4.2] - 2026-07-18
### Changed
- **Daemon LLM chain is now codex -> cc -> claude** (was cc -> claude). `codex exec` makes the house
  top model (gpt-5.6-sol at max reasoning, near-unlimited quota) reachable from this headless daemon
  for both demand classification and @/DM replies, with cc then claude as fallbacks. Runs read-only,
  `--skip-git-repo-check`, `--ephemeral` (no session files pile up under 24/7 use), MCP off; the final
  message is read from `-o` so no transcript leaks in. Resolves codex by PATH then an absolute npm
  fallback (the scheduled task's minimal PATH would otherwise silently slide to the pricier fallback).
  Falls back cleanly if codex is absent, errors, or times out. Reply quality visibly improves.

## [0.4.1] - 2026-07-18
### Fixed
- **Shadow mode no longer silences direct @/DM replies.** The daemon had one gate for all community
  output, so shadow (meant to hold back UNPROMPTED channel auto-replies while you review) also
  swallowed replies to users who @-mentioned or DMed the bot, which just looks broken. Split into
  three gates: `post_direct` (user-initiated @/DM reply; fires in shadow + live), `post_community`
  (unprompted channel auto-reply + reaction on a detected demand; live only), `post_display` (admin
  dashboard; any mode but dry). The reply was always generated fine (the cost chain worked); it was
  only suppressed. `tests/test_bot_modes.py` guards the gate matrix.
- **Reply language follows the user.** The reply prompt now answers in the user's own language
  (English default), instead of occasionally answering an English message in Chinese.

## [0.4.0] - 2026-07-17
Live demand-tap daemon: a persistent gateway service for the interactive half.

### Added
- **`scripts/demand_bot.py`** a discord.py gateway daemon that stays connected (Message Content
  Intent) and, in real time: replies to @-mentions and DMs; buffers monitored-channel messages and
  every `--interval` s runs a cheap regex pre-filter then a background LLM (cc, claude cost chain)
  batch-classifier over the survivors. A high-confidence demand gets a short "logged for the team"
  reply + a bookmark reaction; a low-confidence one gets the reaction only; both upsert into the
  demand pool. Every body is redacted and the author pseudonymized BEFORE the pool or an LLM sees it.
  `--dry-run` logs every action without posting (safe first run against a live server). Bot output is
  dash-normalized (house rule). Requires `discord.py`; uninstall `aiodns` if the gateway cannot
  resolve DNS (this environment needs the threaded resolver).
- **`scripts/demand_pool.py`** the persistent demand pool (`pool/demands.jsonl`): upsert with
  dedup-on-canonical-key (a recurrence bumps last_seen, unions authors so reach = distinct users, and
  merges evidence, then re-scores), plus status (new/ack/planned/shipped/wontfix) and a ranked view
  the daemon renders to an admin display channel. Pure file IO, lock + atomic replace.

### Changed
- The interactive half moves from the daily batch to a continuous service; the daily `DemandMiningEOD`
  becomes the periodic deep re-rank/dedup pass over what the daemon captured live.

## [0.3.0] - 2026-07-17
Live Discord tap: deterministic, config-driven collection from a product's community.

### Added
- **`scripts/pull_discord.py`** the collection path (SKILL.md step 0). It reads the wired product's
  Discord channels via the bot token (REST history, Message Content Intent required; channels +
  `discord_token_ref` come from the companion `registry.json`), and emits a REDACTED corpus:
  every message is scrubbed by `redact.py` and the author id is HMAC-pseudonymized BEFORE it is
  written, so raw PII never leaves this step. Bots/webhooks/empty are skipped; 403/404 channels are
  skipped with a note. Daily run pulls the last `--since-hours` (72); `--full` backfills once. The
  token is never printed, and an unwired tap exits with an init hint (never silently reads nothing).

### Changed
- SKILL.md documents the deterministic collection step; the model no longer reads Discord directly.
- Scoring floors are now a per-product calibration surface: a small community where `reach` equals
  the real distinct-author count needs lower `min_score_to_archive` / `min_score_to_push` than the
  defaults, tuned in the companion config, not here.

## [0.2.1] - 2026-07-16
House style: no en/em dash in published prose, enforced by design.

### Changed
- De-dashed the repo (docs, source comments, output strings): every en/em dash becomes a comma
  or "to". The ASCII hyphen in identifiers, flags, versions, URLs and code is left untouched.
- `digest._inline` normalizes any en/em/bar dash to a comma at render time, so an LLM-supplied
  demand field can never carry a dash into the pushed headlines. The dash set is written as `\u`
  escapes so this source file itself stays dash-free.

### Added
- `tools/dash_guard.py` plus a `dash-guard` CI workflow: prose dashes fail the build. Markdown
  code spans are exempt, and a `dash-guard: allow` line marker permits a rare legitimate dash.

## [0.2.0] - 2026-07-16
Consolidated 'headlines' delivery (ported from `daily-hotspots`, privacy-adapted).

### Changed
- **Delivery model: ONE ranked headlines digest/day, not a Discord embed per demand.** The old
  per-card push (`push_card.push_card` in a loop) plus a second full-markdown push was noisy and
  duplicative. `run.py` now marks the pushable demands as shown (no per-card network call) and
  delivers a single `digest.build_headlines` message: the top `push.max_per_day` (5) archivable
  demands ranked by tier+score, each `**N.【立即·刚需】标题**` (领域 tag = urgency·need-type) + a
  human prose summary (`why` + 建议 `recommendation`, sentence-boundary trimmed) + a
  `grade final_score · RICE=rice_raw · N证据` meta line. Thin days honestly show fewer; an all-cut day
  prints the honest 空日 line. The full markdown (every field + evidence) remains the archived digest.

### Privacy
- **The headline carries NO url and NO @handle, a deliberate divergence from daily-hotspots.** This
  skill mines PRIVATE conversation and redacts at ingest; `push_card.deliver`'s `has_pii` gate is
  fail-closed and aborts on any url/handle. So evidence links stay private and the digest is pointed
  at by a **plain-text** hint (`私有归档 <year>/<file>.md`), never a clickable link.
- **Phone matcher no longer flags calendar dates or year ranges** (shared privacy-core fix, kept
  byte-synced with the `daily-hotspots` sibling): `2026-07-15`, `2020-2026`, `2019 2020 2021` are
  never contact numbers, so `redact()`/`has_pii()` skip them. This ALSO fixes a latent bug where the
  EOD digest's own `YYYY-MM-DD` header tripped `has_pii` and would abort the push on a real run. A
  real phone in the same text is still redacted. Guards: `_ISO_DATE` + `_is_year_run`.

### Ops
- `wrapper.ps1` now commits + pushes `pool/` (demand pool + digests) to the private companion repo
  via the `git@daizedong:` ssh-alias remote after a successful run (best-effort; a push failure never
  fails the run; `secrets/` is `.gitignore`d). Also applies the `$ErrorActionPreference='Continue'`
  fix around the native `claude -p` call so a stderr line can no longer masquerade as a FALSE abort.

### Tests
- `test_gate_digest.py`: +7 headlines tests (tier ranking, 领域 tag, cap + overflow note, cut-noise
  exclusion, honest empty day, why+建议 prose join, injection neutralization, and, critically, that
  the message carries no url and passes the fail-closed `has_pii` egress gate).

## [0.1.2] - 2026-07-06
### Security / privacy
- **Redactor: NFKC hardening.** Full-width / ideographic-dot obfuscated emails (e.g. bob@host。com,
  ｊｏｈｎ＠ｅｖｉｌ．ｃｏｍ, realistic for a CJK product) bypassed Tier-1 regexes and the has_pii DLP.
  redact()/has_pii() now NFKC-normalize + fold confusable dots before matching, so obfuscated
  structured PII is caught. Plain CJK text is not over-redacted.
- **Honesty fix (no over-claim).** SKILL.md advertised a `[PERSON_1]` placeholder + "stores only
  redacted, never raw chat", but names/addresses are the unwired Tier3 NER hook (v0.2). Docs now
  state the true scope: structured PII (email/phone/card/secret/id/url/ip/handle) is stripped;
  **names/addresses are NOT yet redacted, keep them out of ingest** until apply_ner is wired.
### Fixed / added
- **T7 catch-up entry** (`run.py --catch-up`): the tested `catch_up_digests` backfill was invoked by
  nothing; now reachable (idempotent, reads no stdin) for the cron/orchestration layer.
- Removed dead `lib.age_hours` (zero callers).
- Regression tests `tests/test_redact_unicode_and_catchup.py` (+5). 85 passed.

## [0.1.1] - 2026-06-27
### Changed
- **Discord egress unified through Agent Center relay**: pushes now prefer schedule-reminder's
  `relay.py send --stream demand` (per-stream identity in the Agent Center server) when the base
  is installed, and **fall back to the Big Brother relay (send.py) when it is not**, fully
  pluggable, no behaviour change when the base is absent. Existing env/arg overrides still win.

## [0.1.0] - 2026-06-25
### Added
- Initial release, offline skeleton (skill-smith build #6).
- `redact.py`: redact-on-ingest (Tier1 regex+Luhn, Tier2 entropy, unique non-collapsing
  placeholders, HMAC author pseudonyms, egress `has_pii` DLP).
- `extract.py`: 8-label intent normalization, demand-vs-noise gate, JTBD four-force completeness,
  verbatim grounding (reject ungrounded), dual-track explicit/implicit unit builder.
- `dedup.py`: two-gate need-pool dedup (cosine ∧ simhash + subject agreement + candidate-merge
  band), NEW/SUPPRESS/RESURFACE evolution, distinct-author intensity merge, schedule-reminder
  base client (source=demand-mining, ext x_demand_mining_*).
- `score.py`: three orthogonal axes (RICE / Opportunity-ODI / WSJF) + Kano tier floor +
  deterministic 2D tiering + bounded reproducible final score + weight-regression gate.
- `verify_gate.py`: schema + ≥1-internal-evidence + egress DLP, fail-closed; no-filler batch gate.
- `digest.py`: EOD Quick-win/Big-bet split, iteration-direction queue, idempotent digest item,
  bounded catch-up; honest empty day.
- `run.py`: full deterministic pipeline orchestrator (`--dry-run` / `--no-ledger`).
- `wrapper.ps1` + `register-task.ps1`: OS Task Scheduler headless EOD (no CronCreate).
- 7 reference shards (privacy / extract / delegation / scoring / dedup-pool / eod-brainstorm /
  cron-setup); 56 tests (T1-T7).
