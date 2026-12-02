# demand-mining

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v1.0.1](https://img.shields.io/badge/Version-v1.0.1-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v1](https://img.shields.io/badge/Config%20Schema-v1-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

[English](README.md) | 中文

给已发布产品的维护者用：每天从 Discord 社群采集反馈，提炼出显性和隐性需求，跨日去重，用 RICE、Opportunity、WSJF 和 Kano 排好序，每天推一条需求头条，完整汇总存进私有归档。

为什么这样做：模型只负责提出候选，评分、证据准入、去重和发送状态都由本地代码决定，同样的输入总能算出同样的排名。消息在交给模型或写盘之前先脱敏、作者换成假名；脱敏有覆盖不到的地方，所以真实观察只放在 PRIVATE 伴生仓里，头条也不带链接和账号。没有合格需求的那天，就如实输出「今日无合格新需求」。完整理由见 [PHILOSOPHY.md](PHILOSOPHY.md)。

它不是市场调研工具，也不是问卷平台，Kano 是模型给的判断，不是调查数据。

安装：在 Claude Code 里运行 `/plugin install github:DaizeDong/demand-mining`，再按英文 [README](README.md) 装好依赖。真实采集和所有写入都需要一个带 origin 的 PRIVATE 伴生仓，所有配置项及默认值都定义在 [config.schema.json](config.schema.json)，初始化、各功能所需配置和迁移见 [CONFIG.md](CONFIG.md)。

更多文档：

- [README.md](README.md)：安装、示例输出和已知限制
- [SKILL.md](skills/demand-mining/SKILL.md)：每一步怎么跑
- [DATA.md](DATA.md)：私有数据放在哪、怎么初始化和恢复、哪些会自动过期
- [ROADMAP.md](ROADMAP.md)：已承诺、还没做完的工作

## 致谢与引用

本仓库用 [skill-smith](https://github.com/DaizeDong/skill-smith)（MIT）构建，demand-mining 使用自己的 [LICENSE](LICENSE)。引用 demand-mining 请用 [CITATION.cff](CITATION.cff)（GitHub 上的 "Cite this repository"）。
