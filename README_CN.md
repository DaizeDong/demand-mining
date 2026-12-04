# demand-mining

<!-- generated:languages -->
[English](README.md) | **简体中文**
<!-- /generated:languages -->

给已发布的产品做每日需求挖掘：从 Discord 社群收集反馈，用 RICE、Opportunity、WSJF 和 Kano 排出迭代建议，每天推送一条需求头条。

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v2.0.1](https://img.shields.io/badge/Version-v2.0.1-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v2](https://img.shields.io/badge/Config%20Schema-v2-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## 这是什么

这是一个 Claude Code skill，给有 Discord 社群的产品维护者用。REST 拉取和网关守护进程负责采集消息，在任何模型看到之前先脱敏，作者也换成假名。模型提出显性需求和隐性需求（JTBD）；之后的事交给本地代码：每条引文都要能在采集到的原文里找到，再打分、按不同作者跨日去重、把住证据和外发两道关，最后备好 EOD 头脑风暴，分成 Quick-win 和 Big-bet 两个池子。定时任务每天发一条排好序的需求头条，完整汇总存进私有归档。为什么这样设计见 [PHILOSOPHY.md](PHILOSOPHY.md)，每一步怎么跑见 [SKILL.md](skills/demand-mining/SKILL.md)。

<p align="center">
  <a href="docs/diagrams/workflow.png"><img src="docs/diagrams/workflow.png" width="760" alt="定时需求流程：采集并脱敏，分析并排序，检查准入，保存私有产物，经授权的 relay 发送，拿到确认回执即完成，否则等待对账。"></a>
</p>

它不做市场调研（那是 market-intel 的事），不是每日商机雷达（用 daily-hotspots），也不是问卷平台：Kano 只是模型给的近似判断，不是调查数据。

触发词：需求挖掘、demand mining、迭代建议、EOD 汇总，或者每天的定时运行。

## 安装

<!-- generated:install -->
```text
/plugin install github:DaizeDong/demand-mining
```
<!-- /generated:install -->

模型调用和 schema 校验的依赖用 `pip install -r requirements.txt` 安装；负责选定伴生仓的 `fleet_guards` 运行时用 `pip install -e "$(git config --get fleet.guards)"` 安装。

真实采集和所有写入都需要一个带 origin 的 PRIVATE 伴生仓。每个配置项连同默认值都定义在 [config.schema.json](config.schema.json)，[CONFIG.md](CONFIG.md) 把它们列了出来，也讲了怎么设置（先 `config_cli.py init`，再给每个必填项各跑一次 `set`）、各项功能需要哪些配置、怎么切换和恢复。已有的伴生仓升级到新 schema 用 `config_cli.py migrate`。定时任务声明在 [automation/tasks.json](automation/tasks.json)，由 background-task-core 的 `install-skill` 安装；每台机器自己的选择写在伴生仓的 `automation/tasks.local.json` 里。

离线预览不需要伴生仓：

```bash
python skills/demand-mining/scripts/run.py --in candidates.json --dry-run --no-ledger
```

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
