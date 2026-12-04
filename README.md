# demand-mining

<!-- generated:languages -->
**English** | [简体中文](README_CN.md)
<!-- /generated:languages -->

Daily demand mining for a shipped product: collect community feedback from Discord, turn it into
ranked iteration suggestions with RICE, Opportunity, WSJF and Kano, and deliver one headline digest.

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v3.0.0](https://img.shields.io/badge/Version-v3.0.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v2](https://img.shields.io/badge/Config%20Schema-v2-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## What It Is

A Claude Code skill for the maintainer of a product with a Discord community. A REST tap and a
gateway daemon collect messages, redact them and pseudonymize authors before any model sees them.
A model proposes explicit and implicit (JTBD) demands; local code grounds every quote in the
collected text, scores, deduplicates across days by distinct author, gates evidence and egress, and
prepares an EOD brainstorm with Quick-win and Big-bet pools. A scheduled run delivers one ranked
headline message a day and archives the full digest privately. Why it works this way is in
[PHILOSOPHY.md](PHILOSOPHY.md); how each step runs is in [SKILL.md](skills/demand-mining/SKILL.md).

<p align="center">
  <a href="docs/diagrams/workflow.png"><img src="docs/diagrams/workflow.png" width="760" alt="Scheduled demand workflow: collect and redact, analyze and rank, check admission, save private artifacts, send through the authorized relay, and complete with a confirmed receipt or await reconciliation."></a>
</p>

It is not a market-research tool (use market-intel), a daily opportunity radar (use
daily-hotspots) or a survey platform: Kano is a model proxy, not survey data.

Trigger words: 需求挖掘, demand mining, 迭代建议, EOD 汇总, or the daily scheduled run.

## Install

<!-- generated:install -->
```text
/plugin install github:DaizeDong/demand-mining
```
<!-- /generated:install -->

Install the model-routing and schema-validation dependencies with `pip install -r requirements.txt`,
and the `fleet_guards` runtime that selects the companion with
`pip install -e "$(git config --get fleet.guards)"`.

Real collection and every write need a PRIVATE companion repository with an origin. Every setting is
defined in [config.schema.json](config.schema.json) with its default; [CONFIG.md](CONFIG.md) lists
them and shows setup (`config_cli.py init`, then one `set` per required value), the needs of each
capability, switching and restore. An existing companion moves to a new schema with
`config_cli.py migrate`. Scheduled tasks are declared in [automation/tasks.json](automation/tasks.json)
and installed by background-task-core `install-skill`; machine choices go in the companion's
`automation/tasks.local.json`.

An offline preview needs no companion:

```bash
python skills/demand-mining/scripts/run.py --in candidates.json --dry-run --no-ledger
```

## Example Output

The daily headline (synthetic):

```
📊 **需求头条** · 2026-07-15
合格 8 · 精选 5 · 剔噪 1 · 候选 12

**1.【立即·刚需】可靠地导出我的数据**
用户反复手动逐月下载再转表格。建议：一键区间导出 CSV/Excel。
A 78 · RICE=9 · 3证据
```

The tag is urgency and need type. The headline carries no URL or handle, because the egress gate
refuses any link from private conversation; the full digest stays in the private archive. A quiet
day prints `今日无合格新需求`.

## Limits

- Redaction covers structured personal data and conservative name and address patterns. It does
  not remove every name or private fact, so real observations and reports stay private.
- Daemon mode is a deployment choice: `shadow` replies only to direct mentions and DMs. Review the
  deployment before `--mode live`. Daemon code being present does not mean a service is running.
- Observations the privacy screen keeps holding wait in the companion's `data/quarantine/` for a person to replay or
  reject; there is no replay command.
- Competitor status is supplied by the model, not collected, and a ranked demand is not linked to
  the code that would implement it ([ROADMAP.md](ROADMAP.md) R1, R3).
- Kano and implicit-demand recall are model judgments without calibration against real outcomes.

## Documentation

<!-- generated:docs -->
- [CONFIG.md](CONFIG.md)
- [DATA.md](DATA.md)
- [PHILOSOPHY.md](PHILOSOPHY.md)
- [ROADMAP.md](ROADMAP.md)
<!-- /generated:docs -->

## Acknowledgements and Citation

Built with [skill-smith](https://github.com/DaizeDong/skill-smith) (MIT); demand-mining keeps its own [LICENSE](LICENSE). To cite demand-mining, use [CITATION.cff](CITATION.cff) ("Cite this repository" on GitHub).

## License

MIT, see [LICENSE](LICENSE).
