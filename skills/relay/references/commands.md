# 调用参考

在运行脚本前，请确认本机已具备以下环境：

- **Python 3.9+**（Windows 下将示例中的 `python3` 替换为可用的 `python` 或 `py -3`）
- **Git 2.31+**（`implement` 校验 worktree 根路径时使用 `--path-format=absolute`）
- 已登录的 **Codex CLI** 与 **Antigravity CLI（`agy`）**

可通过以下命令查看可用模型与登录状态：

```sh
agy models
codex login status
```

Codex 默认在 `implement` 模式使用 `gpt-6.2-astra`，在 `review` 模式使用 `gpt-6.2-sol`，均可通过 `--model` 覆盖。Gemini 模式必须通过 `--model` 传入 `agy models` 列出的 `gemini-*` 模型标识。

## 通用参数与目录约定

在目标仓库之外为当前任务创建临时目录 `$run`，每个并发任务使用独立的简报与输出路径。以下示例中的 `$repo`、`$worktree`、`$skill_dir` 均须替换为实际绝对路径。

| 参数 | 适用模式 | 说明 |
| --- | --- | --- |
| `--cwd` | 全部 | 目标工作目录；`implement` 模式下必须是独立 Git worktree 根目录 |
| `--brief` | 全部 | UTF-8 编码的任务简报文件路径（内容不能为空） |
| `--output` | 全部 | 结果输出文件路径；父目录须已存在、路径须位于 `--cwd` 之外，且文件尚不存在 |
| `--model` | 全部 | Gemini 模式必填（`gemini-*`）；Codex 模式可选 |
| `--effort` | `implement` / `review` | Codex 推理强度：`medium`、`high` 或 `xhigh`（`implement` 默认 `xhigh`，`review` 默认 `high`） |
| `--timeout` | 全部 | CLI 超时秒数，默认 `plan` 600 秒、`copy` 600 秒、`implement` 1200 秒、`review` 600 秒 |

## 1. 开工前并行出方案（`plan`）

将用户原话与客观项目背景写入 `$run/gemini-brief.md`（不含 Claude 草稿或倾向结论）。使用 Claude Code Bash 工具的 `run_in_background: true` 在后台启动以下命令，同时在当前会话独立撰写 Claude 方案；待 Claude 草稿完成后再读取 `$run/gemini-plan.md`：

```bash
python3 "$skill_dir/scripts/relay.py" plan \
  --cwd "$repo" \
  --brief "$run/gemini-brief.md" \
  --output "$run/gemini-plan.md" \
  --model "$gemini_model"
```

脚本通过标准输入调用 `agy` 的 `--mode plan --sandbox`，要求只读核查项目文件并将结果写回指定的 `--output`。注意：操作系统沙箱隔离能力取决于本机 Antigravity 安装配置，plan 模式本身不提供文件系统硬隔离保证。

## 2. 文案与交互顾问（`copy`）

简报中说明目标用户、核心操作、当前界面设计与已实现的后端能力。脚本只输出建议，由 Claude 对照真实能力核实后改稿：

```bash
python3 "$skill_dir/scripts/relay.py" copy \
  --cwd "$repo" \
  --brief "$run/copy-brief.md" \
  --output "$run/copy-advice.md" \
  --model "$gemini_model"
```

## 3. 交给 Codex 实现（`implement`）

在目标仓库外基于当前已提交的 `HEAD`（或指定的有效基线提交）创建独立 worktree，确认基线已包含本任务依赖后再派单：

```bash
git -C "$repo" worktree add --detach "$worktree" HEAD
python3 "$skill_dir/scripts/relay.py" implement \
  --cwd "$worktree" \
  --brief "$run/codex-brief.md" \
  --output "$run/codex-result.md"
```

简报中须明确接口契约、允许改动的路径、验收命令与边界约束。脚本会校验 `--cwd` 是否为独立 Git worktree 根目录，并以 `workspace-write` 沙箱、禁用外网与网页搜索启动 Codex。

若同一模块需要追加修改，可在同一 worktree 中使用新简报和新输出路径发起下一轮会话，并在简报中声明须保留的已有改动。验收与整合完成前不要删除 worktree。

## 4. 交付前独立审查（`review`）

审查简报需列出基线版本、本次改动摘要、受影响路径（含新增文件）、验收条件及目标提交。高风险改动（涉及资金、鉴权、外发消息或生产数据）传入 `--effort xhigh`：

```bash
python3 "$skill_dir/scripts/relay.py" review \
  --cwd "$repo" \
  --brief "$run/review-brief.md" \
  --output "$run/review-1.md" \
  --effort xhigh
```

修复问题后进入第二轮审查时，请使用新的简报与输出路径（如 `review-2.md`）。

## 超时与排障

- CLI 非零退出或超时时，脚本会向 stderr 输出错误并以非零状态退出，且不会创建 `--output` 文件。
- 先检查 `codex login status`、`agy models` 登录态、模型标识及 CLI 版本是否可用。
- `implement` 超时后，先进入对应 worktree 检查已产生的文件改动与日志，再决定继续追加还是重新派单；必要时使用 `--timeout` 调大限时。
- 以上命令均直接调用官方 CLI，不依赖原作者私有脚本。

[Antigravity CLI 无界面模式](https://antigravity.google/docs/cli/headless/) · [Codex CLI 命令参考](https://developers.openai.com/codex/cli/reference)
