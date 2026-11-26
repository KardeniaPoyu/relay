<img src="docs/relay.png" alt="Relay · Claude Code 的三模型协作 Skill" width="100%">

[English](README.en.md) · [流程图](skills/relay/assets/workflow.png) · [Skill 源码](skills/relay/SKILL.md) · [MIT](LICENSE)

**Relay 让 Claude Code 主控，Gemini 并行出方案，Codex 实现，Claude 亲自验收。**

适合架构调整、数据设计和接口明确的大功能。小改动由 Claude 直接完成。

## 怎么协作

| 阶段 | 怎么做 |
| --- | --- |
| **开工前** | Claude 先后台启动 Gemini，再独立写自己的方案。Gemini 只收到用户原话和客观背景。 |
| **定稿** | 两份方案完成后，Claude 对照代码核实分歧、合成一份，交给用户拍板。 |
| **实现** | Claude 定接口与验收标准，把独立模块交给 Codex 在 Git worktree 中实现。前端和联调由 Claude 负责，Gemini 可提供文案与交互建议。 |
| **验收** | Claude 检查实际 diff、重跑测试。采用 PR 的项目可在 CI 前加最多两轮 Codex 审查。 |

<details>
<summary>展开四泳道流程图</summary>

![用户提需求后，Claude 与 Gemini 并行独立规划，用户拍板，Codex 实现，Claude 验收](skills/relay/assets/workflow.png)

</details>

## 安装

准备 **Claude Code、Python 3.9+、Git**，以及已登录的 **Codex CLI** 和 **Antigravity CLI（`agy`）**。用 `codex login status` 和 `agy models` 检查登录和模型列表。

从仓库根目录运行以下命令，把 `skills/relay` 装到 Claude Code 的个人 Skill 目录。

**macOS / Linux / Git Bash**

```sh
mkdir -p ~/.claude/skills
cp -R skills/relay ~/.claude/skills/
```

**Windows PowerShell**

```powershell
$skillsPath = Join-Path $HOME '.claude/skills'
New-Item -ItemType Directory -Force -Path $skillsPath | Out-Null
Copy-Item -LiteralPath 'skills/relay' -Destination $skillsPath -Recurse
```

只在一个项目使用时，把整个 `skills/relay` 目录复制到该项目的 `.claude/skills/`。然后在目标项目里打开 Claude Code。

```text
/relay 给账单导出加后台任务。先出两份方案，我确认后再实现。
```

Relay 会先给你一份合稿，说明共识和关键取舍。你确认后，Claude 才按定稿派单，最后回报实测结果。模型选择、超时和手动命令见[调用说明](skills/relay/references/commands.md)。

## 开发

```sh
python -m unittest discover -s tests -v
```

测试调用本地的模拟模型 CLI，并用真实 Git worktree 验证隔离派单。测试无需模型账号。提 PR 时附上复现方式和测试结果。

## 致谢

工作流来自数字生命卡兹克的分享。Relay 独立实现了脚本，并按原帖重绘了流程图。[阅读原帖](https://x.com/i/article/2124679419419860992)
