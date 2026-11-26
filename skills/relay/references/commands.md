# 调用工具

需要 Python 3.9+、Git 2.31+（用于检查 worktree 路径）、已登录的 Codex CLI 和 Antigravity CLI（`agy`）。命令在 Claude Code 的 Bash 中运行。Windows 下把 `python3` 替换成实际可用的 `python` 或 `py -3`。用 `agy models` 查可用的 Gemini 模型标识。Codex 默认用 `gpt-6.2-astra` 实现和 `gpt-6.2-sol` 审查，可通过 `--model` 换成账户可用的模型。

在仓库外建一个本次任务专用的临时目录 `$run`，每个并发任务使用不同的简报和输出路径。示例中的 `$repo`、`$worktree` 和 `$skill_dir` 用实际绝对路径，`$gemini_model` 用 `agy models` 中的 Gemini 标识。`--brief` 读取 UTF-8 文件。`--output` 指向一个尚不存在的文件，父目录应已存在。

| 命令 | 参数 |
| --- | --- |
| `init` | `--session`、仓库根目录 `--cwd`、原始简报 `--brief` |
| `plan` | `--session`、Gemini `--model`，可加 `--timeout` |
| `draft` / `approve` | `--session`、草稿或定稿 `--brief` |
| `compare` / `status` | `--session`，其中 `compare` 还需 `--output` |
| `copy` / `implement` / `review` | `--cwd`、`--brief`、`--output`，Gemini 须指定 `--model`，`implement` 可绑定 `--session` |

## 开工前并行出方案

写 `$run/request.md`，只包含用户原话与必要的客观背景。初始化一次后，先以后台任务执行 `plan`，Claude 在当前会话独立出方案。

```bash
python3 "$skill_dir/scripts/relay.py" init --cwd "$repo" \
  --brief "$run/request.md" --session "$run/relay.sqlite"

# 这条用 Bash 工具的 run_in_background: true 执行
python3 "$skill_dir/scripts/relay.py" plan \
  --session "$run/relay.sqlite" --model "$gemini_model"

# Claude 写完自己的草稿后执行
python3 "$skill_dir/scripts/relay.py" draft \
  --session "$run/relay.sqlite" --brief "$run/claude.md"
python3 "$skill_dir/scripts/relay.py" compare \
  --session "$run/relay.sqlite" --output "$run/comparison.md"
```

脚本用初始化时保存的简报启动全新的 `agy` plan 会话，把结果存入本地 SQLite。两份草稿齐备后，`compare` 才会创建文件。合稿前核实分歧。用户批准合稿后保存定稿，并记录内容摘要：

```bash
python3 "$skill_dir/scripts/relay.py" approve \
  --session "$run/relay.sqlite" --brief "$run/approved-plan.md"
python3 "$skill_dir/scripts/relay.py" status --session "$run/relay.sqlite"
```

SQLite 文件有原始需求和两份草稿，留在本地工作目录，别提交或共享。摘要能标识脚本用的是哪一版定稿，用户是否批准由 Claude 根据对话确认。操作系统沙箱是否可用取决于本机 Antigravity 安装。

## 文案与交互顾问

```bash
python3 "$skill_dir/scripts/relay.py" copy --cwd "$repo" \
  --brief "$run/copy-brief.md" --output "$run/copy-advice.md" --model "$gemini_model"
```

简报包含目标用户、核心操作、当前设计和已实现的能力。脚本只要求给出建议，由 Claude 核实并改稿。

## 交给 Codex 实现

在仓库外为独立模块创建 worktree。以下命令使用当前已提交的 HEAD。需要另一基线时换成相应提交，先确认 worktree 包含本任务依赖的内容。

```bash
git -C "$repo" worktree add --detach "$worktree" HEAD
python3 "$skill_dir/scripts/relay.py" implement --cwd "$worktree" \
  --brief "$run/codex-brief.md" --output "$run/codex-result.md" \
  --session "$run/relay.sqlite"
```

简报写明接口、允许改动的路径、验收命令与边界。带 `--session` 时，脚本核对 worktree 属于同一个仓库以及定稿是否已保存，再把保存的定稿交给 Codex。Codex 以 `workspace-write` 启动，由 Claude 检查和整合。独立使用旧的 `plan` 或 `implement` 时可省略 `--session`，这种方式由调用者自行管理方案的交换和批准。

## 交付前审查

```bash
python3 "$skill_dir/scripts/relay.py" review --cwd "$repo" \
  --brief "$run/review-brief.md" --output "$run/review-1.md"
```

审查简报列出基线、本次改动、受影响路径（含新增文件）、验收条件，以及审查目标版本。需要深审时加 `--effort xhigh`。修复后第二轮用新的简报和输出路径。

CLI 错误或超时时脚本退出非零，不发布结果。先核对登录、模型或 CLI 版本。实现超时后，先看 worktree 实际改动再重派。`--timeout` 可以按任务需要覆盖默认的 10 分钟（Gemini）、20 分钟（实现）或 10 分钟（审查）。以上命令不依赖原作者的私有脚本。

[Antigravity CLI 无界面模式](https://antigravity.google/docs/cli/headless/) · [Codex CLI 命令参考](https://developers.openai.com/codex/cli/reference)
