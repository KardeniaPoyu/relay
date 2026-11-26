<p align="center">
  <img src="docs/relay.png" alt="Relay：双方案独立起草，批准一份再交给 Codex" width="100%">
</p>

<p align="center">
  <a href="https://github.com/KardeniaPoyu/relay/actions/workflows/tests.yml"><img src="https://github.com/KardeniaPoyu/relay/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-88d7b7" alt="MIT license"></a>
</p>

<p align="center"><a href="README.en.md">English</a> · <a href="#快速开始">快速开始</a> · <a href="#离线演示">离线演示</a> · <a href="skills/relay/assets/workflow.png">四泳道流程图</a></p>

**Relay 是一个 Claude Code Skill。** Claude 和 Gemini 根据同一需求并行出方案，等两份草稿齐备才集中对照。你拍板后，Codex 在独立 Git worktree 按批准的版本实现，Claude 最后亲自检查 diff、重跑测试。

适合需要提前做取舍的任务，例如改数据模型、引入新依赖、拆后端模块。小改动由 Claude 直接完成。

## 快速开始

在目标项目里运行：

```sh
npx skills add KardeniaPoyu/relay --skill relay -a claude-code
```

打开 Claude Code，试一个真正需要做取舍的需求：

```text
/relay 给账单导出加后台任务。保留同步接口，先对照两份方案，我确认后再实现。
```

正式运行需要 **Claude Code、Python 3.9+、Git 2.31+** 和已登录的 **Codex CLI、Antigravity CLI（agy）**。可以用 `codex login status` 和 `agy models` 检查。上面的安装器需要 Node.js 22.20+。也可以[手动安装](docs/install.md)。

## 三次交接

| 交接 | Relay 怎么做 |
| --- | --- |
| **需求 → 双方案** | Gemini 只收到冻结的需求和客观背景。Claude 同时写自己的草稿。Relay 的对照命令等两份都保存后才生成对照包。 |
| **拍板 → 开发** | Claude 核实分歧并交你拍板。Relay 保存定稿和 SHA-256 摘要，把定稿原文随任务简报送给 Codex。带会话的派单要求已记录定稿，且 worktree 属于同一仓库。 |
| **开发 → 验收** | Claude 按定稿验收，自己看改动和测试结果。采用 PR 的项目可用最多两轮 Codex 审查。 |

会话保存在仓库外的本地 SQLite 文件里。对照命令控制草稿何时被展示，用户是否拍板由 Claude 根据对话确认。Gemini 的工作区与工具权限由 Antigravity 管理。[运行细节](skills/relay/references/commands.md)

<details>
<summary>展开四泳道流程图</summary>

![用户提需求后，Claude 与 Gemini 并行独立规划，用户拍板，Codex 实现，Claude 验收](skills/relay/assets/workflow.png)

</details>

## 离线演示

克隆仓库后运行这条命令。它用预设方案演示真实的会话、对照和批准流程，只需要 Python 和 Git。

```sh
python examples/demo.py
```

```text
Session initialized.
Gemini draft recorded.
Before Claude's draft: relay: Still waiting for a draft from Claude.
Claude draft recorded.
Comparison written. Claude can now synthesize the two proposals.
```

示例中，Claude 提出去重，Gemini 提出复用现有后台任务和文件过期规则。合稿同时采纳了这些可以验证的建议。

## 参与

欢迎提交能复现的派单、兼容性或安装问题。模型适配测试使用模拟 CLI 和真实 Git worktree，在 Linux、Windows、macOS 上运行。[贡献说明](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

Relay 受数字生命卡兹克的工作流启发。并行规划和模型分工来自原帖，方案会话、对照与定稿交接是 Relay 的实现。[阅读原帖](https://x.com/Khazix0918/status/2124680457623425334)
