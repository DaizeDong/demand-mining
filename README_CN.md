# demand-mining

<!-- generated:languages -->
[English](README.md) | **简体中文**
<!-- /generated:languages -->

这款 Claude Code 技能给有 Discord 社群的产品维护者用。它每天从用户反馈里找出功能需求，用 RICE 排优先级，汇成一份日报。

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v3.0.2](https://img.shields.io/badge/Version-v3.0.2-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v2](https://img.shields.io/badge/Config%20Schema-v2-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## 这是什么

同一个需求连着几天有人提，demand-mining 会把它们归到一起，统计有多少人提过。它只读取你指定的 Discord 频道，消息先脱敏，再交给模型分析。用作证据的每条引文都要能在原文中找到。每天的头条列出证据够充分的需求，完整版日报保存在你的私有仓库里。

<p align="center">
  <a href="docs/diagrams/workflow.png"><img src="docs/diagrams/workflow.png" width="760" alt="定时需求流程：采集并脱敏，分析并排序，检查准入，保存私有产物，经授权的 relay 发送，拿到确认回执即完成，否则等待对账。"></a>
</p>

## 同类项目

<!-- generated:comparison -->
| 项目 | 反馈来源 | 产出 |
|---|---|---|
| **[demand-mining](skills/demand-mining/SKILL.md)** | 指定 Discord 频道里的消息 | 跨天合并相同需求，用 RICE 评分，每天发一条头条，完整日报存入私有仓库 |
| [Feature Prioritization (RICE)](https://github.com/brandonsgitstub/feature-prio-skill) | 已有的待办清单或客户需求，评分时与用户逐项确认 RICE 估算值 | Excel 优先级评分表，以及解释排序理由和取舍的 Word 简报 |
| [User Research Synthesis (Anthropic)](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/README.md) | 访谈笔记、问卷回答和客服工单 | 归纳研究主题、梳理用户画像，列出有证据支持的产品机会 |
| [App Store Optimization Reviews](https://github.com/johnisanerd/claude-skill-app-store-optimization-reviews) | 通过 Apify 收集自家应用和竞品在 Apple App Store 的评论 | 归纳常见抱怨，比较各版本的评分走势，按国家整理反馈以便修改商店介绍 |

资料核对日期为 2026-12-06，项目链接指向各自的说明。

- 在全新的 Windows Python 环境中，安装后的技能用一条合成需求生成了一张卡片，并判定它符合归档条件。这次离线预览没有用到伴生仓或账本。 (2026-12-06, [证据](skills/demand-mining/scripts/run.py))
<!-- /generated:comparison -->

## 安装

在 Claude Code 2.1.275 及以上版本中使用第一条命令。其他支持 skills CLI 的工具可以用第二条。

<!-- generated:install -->
```text
/plugin install demand-mining --marketplace DaizeDong/demand-mining
```

```bash
npx skills add DaizeDong/demand-mining
```
<!-- /generated:install -->

要离线预览自己的候选需求，把它们写成 JSON 数组，保存为 `candidates.json`，然后在仓库根目录运行以下命令。

```bash
python -m pip install "jsonschema>=4.17" tzdata git+https://github.com/DaizeDong/fleet-guards.git
python skills/demand-mining/scripts/run.py --in candidates.json --dry-run --no-ledger
```

采集 Discord 消息需要私有的 `credvault` 包，还要给机器人开启 Message Content Intent。每日任务还依赖 `requirements.txt` 中的私有包 `llmcall`、一个私有伴生仓、schedule-reminder 账本和发送日报的中继。先完成配置，再启用 Windows 计划任务。[配置说明](CONFIG.md) · [计划任务](automation/tasks.json)

## 输出示例

每日头条（合成数据）：

```
📊 **需求头条** · 2026-07-15
合格 8 · 精选 5 · 剔噪 1 · 候选 12

**1.【立即·刚需】可靠地导出我的数据**
用户反复手动逐月下载再转表格。建议：一键区间导出 CSV/Excel。
A 78 · RICE=9 · 3证据
```

方括号里的标签是紧迫程度和需求类型。头条里没有链接，也没有账号名，因为外发关卡会拒掉任何来自私下对话的链接；完整汇总留在私有归档里。没有合格需求的那天，输出 `今日无合格新需求`。

## 已知限制

- 脱敏能覆盖结构化的个人数据，以及一些保守的人名和地址模式，但去不掉所有人名和私事，所以真实观察和报告只放在私有仓里。
- 守护进程跑哪种模式由部署决定：`shadow` 只回复直接 @ 和私信。切到 `--mode live` 之前先检查部署。仓里有守护进程的代码，不代表服务在跑。
- 被隐私筛查一再拦下的观察会留在伴生仓的 `data/quarantine/`，等人来重放或驳回；目前没有重放命令。
- 竞品动态由模型提供，不是采集来的；排好序的需求也还没有关联到实现它的代码（[ROADMAP.md](ROADMAP.md) R1、R3）。
- Kano 和隐性需求的召回都是模型的判断，还没拿真实结果校准过。

## 文档

<!-- generated:docs -->
- [CONFIG.md](CONFIG.md)（英文）
- [DATA_CN.md](DATA_CN.md)
- [PHILOSOPHY.md](PHILOSOPHY.md)（英文）
- [ROADMAP.md](ROADMAP.md)（英文）
<!-- /generated:docs -->

## 致谢与引用

本仓库用 [skill-smith](https://github.com/DaizeDong/skill-smith)（MIT）构建，demand-mining 使用自己的 [LICENSE](LICENSE)。引用 demand-mining 请用 [CITATION.cff](CITATION.cff)（GitHub 上的 "Cite this repository"）。

## 许可

MIT，见 [LICENSE](LICENSE)。
