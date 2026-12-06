# demand-mining

<!-- generated:languages -->
**English** | [简体中文](README_CN.md)
<!-- /generated:languages -->

A Claude Code skill for product maintainers who want a daily digest of Discord user feedback and feature requests ranked with RICE.

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v3.1.0](https://img.shields.io/badge/Version-v3.1.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v2](https://img.shields.io/badge/Config%20Schema-v2-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## What It Is

When the same request keeps coming up in chat, demand-mining groups mentions across days and
counts distinct authors. It reads the Discord channels you configure, redacts messages before
model analysis, and checks each supporting quote against the conversation. The daily headline
highlights requests that meet the evidence threshold. The full digest stays in your private archive.

<p align="center">
  <a href="docs/diagrams/workflow.png"><img src="docs/diagrams/workflow.png" width="760" alt="Scheduled demand workflow: collect and redact, analyze and rank, check admission, save private artifacts, send through the authorized relay, and complete with a confirmed receipt or await reconciliation."></a>
</p>

## Alternatives

<!-- generated:comparison -->
| Project | Feedback Source | What You Get |
|---|---|---|
| **[demand-mining](skills/demand-mining/SKILL.md)** | Messages from configured Discord channels | Daily headline and private digest of requests, grouped across days and scored with RICE |
| [Feature Prioritization (RICE)](https://github.com/brandonsgitstub/feature-prio-skill) | A backlog or list of customer requests, with RICE estimates discussed with the user | Ranked Excel scorecard and a Word brief explaining priorities and trade-offs |
| [User Research Synthesis (Anthropic)](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/README.md) | Interview notes, survey responses and support tickets | Research themes, user personas and product opportunities with supporting evidence |
| [App Store Optimization Reviews](https://github.com/johnisanerd/claude-skill-app-store-optimization-reviews) | Apple App Store reviews for your app and competing apps, collected through Apify | Recurring complaints, rating trends by version and feedback by country for listing updates |

Project documentation checked on 2026-12-06.

- In a fresh Windows Python environment, the installed skill's offline preview built one card from one synthetic request and marked it eligible for the archive. The preview used no companion or ledger. (2026-12-06, [evidence](skills/demand-mining/scripts/run.py))
<!-- /generated:comparison -->

## Install

In Claude Code 2.1.275 or later, use the first command. For agents that support the skills CLI, use the second.

<!-- generated:install -->
```text
/plugin install demand-mining --marketplace DaizeDong/demand-mining
```

```bash
npx skills add DaizeDong/demand-mining
```
<!-- /generated:install -->

To preview your own candidates offline, save them as a JSON array in `candidates.json` and run these commands from the repository root.

```bash
python -m pip install "jsonschema>=4.17" tzdata git+https://github.com/DaizeDong/fleet-guards.git
python skills/demand-mining/scripts/run.py --in candidates.json --dry-run --no-ledger
```

Live Discord collection requires access to the private `credvault` package and a bot with Message
Content Intent. The daily job also uses the private `llmcall` dependency in `requirements.txt`,
a private companion repository, a schedule-reminder ledger and a delivery relay. Configure these
before enabling the Windows scheduled task. [Configuration](CONFIG.md) · [Scheduled Tasks](automation/tasks.json)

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
