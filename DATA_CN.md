# 私有数据与保留期

<!-- generated:languages -->
[English](DATA.md) | **简体中文**
<!-- /generated:languages -->

这一页讲 demand-mining 把真实数据放在哪、怎么初始化、查看和恢复，以及哪些东西会自己过期。每个文件放在哪，只在 [layout.json](layout.json) 里用一棵带说明的树声明一次，下面就是这棵树。各项设置、默认值和首次配置见 [CONFIG.md](CONFIG.md)。

## 数据放在哪

配置、密钥和所有运行记录都放在一个带远端的 PRIVATE 伴生仓里，从不进这个公开仓。`fleet_guards.runtime` 依次看 `--config-dir`、`DEMAND_MINING_CONFIG`，最后是能证明身份的同级目录 `<本仓>-config`。代码从不写路径，只向布局要一个地址（`demands`、`run-state`、`binding-eod`），放在哪由树决定。

- `config/` 和 `secrets/` 是机主写的：设置、每个产品一个文件，还有作者化名背后的 HMAC 盐。
- `data/` 是 skill 写的：需求池、每次运行一个文件夹、每个"产品加时区"一个文件夹（记着各类运行停在哪）、单张卡片的发布记录、被隔离的观察、日志，以及 `history/`：旧版本留下、已经没有代码读的记录。
- 本机目录（`%LOCALAPPDATA%/skill-local/demand-mining-<id>`）放丢了也无妨的东西：进程锁、手动采集的语料、可选的化名映射和备份用的临时文件。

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

## 读可以降级，写必须失败

离线预览（`run.py --in candidates.json --dry-run --no-ledger`）没有伴生仓也能跑，用的是 `config.schema.json` 里的默认值。所有写入都要选中的 PRIVATE 伴生仓：普通目录、本源码树里的路径或者显式给错的选择，都会带着提示停下，不会退回本仓或别的目录。

## 初始化与查看

1. 先建好带远端的 PRIVATE 伴生仓。
2. 运行 `config_cli.py init --config-dir <伴生仓目录>`，按 [CONFIG.md](CONFIG.md) 加上产品，再跑 `verify_config.py`：它检查配置、运行身份和盐，并打印伴生仓和本机目录的位置。
3. 运行 `scheduled.py --preflight`，不调模型就能检查采集和投递的依赖。

想看存了什么，就看伴生仓的 Git 历史：`data/demands.jsonl` 是需求池，`data/runs/<run>/` 里是每次运行的交接、计划、摘要、清单和投递回执。

## 保留期

需求池只存提炼过、脱敏过的需求，作者用化名表示，原始对话从不进去。只有本机的临时目录会过期：`corpus/` 里的语料按产品的 `privacy /raw_retention_days`（默认 14 天），`pseudo-maps/` 里的化名映射按 `privacy /pseudo_map_retention_days`（默认 7 天）。定时运行在采集前删掉过期文件；`retention.py plan` 只列出来，不删。伴生仓里的东西都不过期，而且删掉工作树里的文件也删不掉历史。完整规则见 [reference/privacy.md](skills/demand-mining/reference/privacy.md#retention)。

## 恢复、迁移与升级

启用任何写入之前，先恢复伴生仓、凭据和共用的 schedule-reminder 账本；HMAC 盐要和用过它的需求池一起恢复。换到另一个伴生仓时，把 `DEMAND_MINING_CONFIG` 指过去或传 `--config-dir`，先跑 doctor 和 `scheduled.py --preflight`，把没对账的投递和检查点处理完，再开始新的采集。`DEMAND_MINING_DATA_DIR` 已停用，设了会被拒绝；改用 `DEMAND_MINING_CONFIG` 指向伴生仓根目录。

2.x 版本写出的伴生仓用 `python skills/demand-mining/config/migrations/0002_layout.py` 升级：先看它打印的计划，再在守护进程和定时任务都暂停时加 `--apply` 运行。它把每个文件挪到对应节点，把运行记录里存的路径改成相对伴生仓的路径，写好生成的 `.gitignore` 和版本戳，全部暂存；之后重新生成伴生仓 README，看一遍 `git diff --cached` 再提交。
