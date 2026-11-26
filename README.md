<p align="center">
  <img src="docs/relay.png" alt="Relay · Claude Code 的三模型协作 Skill" width="100%">
</p>

<p align="center">
  <a href="README.en.md">English</a> ·
  <a href="skills/relay/assets/workflow.png">协作流程图</a> ·
  <a href="skills/relay/SKILL.md">Skill 定义</a> ·
  <a href="skills/relay/references/commands.md">调用参考</a> ·
  <a href="LICENSE">MIT License</a>
</p>

**Relay** 是一个面向 Claude Code 的三模型协作 Skill：**Claude 主控与验收，Gemini 并行出方案，Codex 在独立 worktree 中实现与审查。**

适合架构调整、数据模型设计、接口边界清晰的大型功能。局部样式或小改动仍由 Claude 直接完成，避免不必要的调度开销。

## 核心机制

- **信息隔离的独立规划**：Claude 后台启动 Gemini 后立即撰写自己的方案。Gemini 的简报只包含用户原话与客观背景，不传入 Claude 草稿或历史推演，防止方案趋同。
- **事实核验后再拍板**：两份方案完成后，Claude 逐项对照源码与测试核实分歧，合成为一份包含共识、取舍与风险的定稿，交由用户确认。
- **Worktree 强隔离实现**：`relay.py implement` 强制校验 `--cwd` 必须是独立 Git worktree 根目录，关闭外网与网页搜索权限，并将产物与回执写到目标仓库之外。
- **实测验收与独立审查**：Claude 亲自检查实际 diff、重跑测试并走通正常入口；采用 PR 的项目可在 CI 前追加最多两轮只读 Codex 审查。

## 协作流程

| 阶段 | 执行方式 |
| --- | --- |
| **1. 并行规划** | Claude 先核对代码与约束，再后台启动 Gemini `plan`（只读），同时独立完成自己的方案。 |
| **2. 核实定稿** | 两份方案就绪后，Claude 对照代码核实事实差异并合成一稿，由用户拍板定案。 |
| **3. 设计与实现** | Claude 设计前端、定义接口与验收命令，把独立模块派单给 Codex 在 Git worktree 中实现；整页或核心交互可调用 Gemini `copy` 做一次只读复核。 |
| **4. 验收与交付** | Claude 整合改动、检查实际 diff 并运行测试。走 PR 流程的仓库可按权限执行最多两轮 `review` 后进入 CI、合并与发布。 |

<details>
<summary>展开四泳道协作流程图</summary>

![Relay 三模型协作泳道图：Claude 与 Gemini 并行规划，用户拍板，Codex 在 worktree 实现，Claude 验收](skills/relay/assets/workflow.png)

</details>

## 安装

### 前置条件

- **Claude Code**、**Python 3.9+**、**Git 2.31+**（`implement` 的 worktree 路径校验依赖 `--path-format=absolute`）
- 已登录的 **Codex CLI** 与 **Antigravity CLI（`agy`）**，可通过以下命令确认状态与可用模型：

```sh
codex login status
agy models
```

### 安装 Skill

从仓库根目录执行以下命令，将 `skills/relay` 复制到 Claude Code 的个人 Skill 目录：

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

若只希望在单个项目内启用，把 `skills/relay` 目录复制到该项目的 `.claude/skills/` 即可。

## 快速开始

在目标项目目录启动 Claude Code，用 `/relay` 发起协作任务：

```text
/relay 给账单导出加后台任务。先出两份方案，我确认后再实现。
```

Relay 会先输出综合方案，明确双方共识、舍弃项与需要你拍板的取舍；获得确认后，Claude 再拆分任务、派单给 Codex 并在最后回报实测结果。

脚本参数、默认模型、超时配置与手动调试示例见 [调用参考](skills/relay/references/commands.md)。

## 仓库结构

```text
.
├── docs/                           # README 主视觉与英文流程图
├── skills/relay/
│   ├── SKILL.md                    # Claude Code Skill 核心指令
│   ├── assets/workflow.png         # 中文四泳道协作流程图
│   ├── references/commands.md      # CLI 调用与参数参考
│   └── scripts/relay.py            # 封装 agy / codex 的跨平台调度脚本
└── tests/                          # 基于模拟 CLI 与临时 worktree 的单元测试
```

## 开发与测试

```sh
python -m unittest discover -s tests -v
```

测试通过本地 `tests/fake_cli.py` 模拟两个模型 CLI 的标准输出与约束检查，并创建真实的临时 Git worktree 验证隔离派单，全程无需真实模型账号。

提交 PR 时请一并附上复现命令与本地测试输出。

## 致谢

协作工作流灵感来自数字生命卡兹克（[@Khazix0918](https://x.com/Khazix0918)）的实践分享。Relay 在此基础上独立实现了跨平台调度脚本与隔离约束，并重绘了四泳道协作图。[阅读原帖](https://x.com/i/article/2124679419419860992)
