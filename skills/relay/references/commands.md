# 调用工具

需要 Python 3.9+、Git、已登录的 Codex CLI 和 Antigravity CLI（`agy`）。命令在 Claude Code 的 Bash 中运行。Windows 下把 `python3` 替换成实际可用的 `python` 或 `py -3`。用 `agy models` 查可用的 Gemini 模型标识。Codex 默认用 `gpt-6.2-astra` 实现和 `gpt-6.2-sol` 审查，可通过 `--model` 换成账户可用的模型。

在仓库外建一个本次任务专用的临时目录 `$run`，每个并发任务使用不同的简报和输出路径。示例中的 `$repo`、`$worktree` 和 `$skill_dir` 用实际绝对路径，`$gemini_model` 用 `agy models` 中的 Gemini 标识。`--brief` 读取 UTF-8 文件。`--output` 指向一个尚不存在的文件，父目录应已存在。

## 开工前并行出方案

写 `$run/gemini-brief.md`，只包含用户原话与必要的客观背景。后台启动以下命令，随后 Claude 开始写自己的方案。Claude 草稿完成后才读取 `gemini-plan.md`。

```bash
python3 "$skill_dir/scripts/relay.py" plan --cwd "$repo" \
  --brief "$run/gemini-brief.md" --output "$run/gemini-plan.md" --model "$gemini_model"
```

Claude 使用 Bash 工具的 `run_in_background: true` 挂起调用，随后在当前会话继续规划。脚本将一次请求从标准输入交给 `agy` 的 plan 模式，要求只读查项目文件，并只写指定的结果文件。操作系统沙箱是否可用取决于本机 Antigravity 安装，plan 模式不是文件系统隔离保证。待 Gemini 返回独立方案后核验其中的事实，再一起定稿。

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
  --brief "$run/codex-brief.md" --output "$run/codex-result.md"
```

简报写明接口、允许改动的路径、验收命令与边界。脚本只在 Git 的独立 worktree 根目录接受实现请求。Codex 以 `workspace-write` 启动，由 Claude 检查和整合改动。追加任务可用新简报在同一 worktree 启动新会话，并明确指出要保留的已有改动。保留 worktree 直到验收和整合完成。

## 交付前审查

```bash
python3 "$skill_dir/scripts/relay.py" review --cwd "$repo" \
  --brief "$run/review-brief.md" --output "$run/review-1.md"
```

审查简报列出基线、本次改动、受影响路径（含新增文件）、验收条件，以及审查目标版本。需要深审时加 `--effort xhigh`。修复后第二轮用新的简报和输出路径。

CLI 错误或超时时脚本退出非零，不发布结果。先核对登录、模型或 CLI 版本。实现超时后，先看 worktree 实际改动再重派。`--timeout` 可以按任务需要覆盖默认的 10 分钟（Gemini）、20 分钟（实现）或 10 分钟（审查）。以上命令不依赖原作者的私有脚本。

[Antigravity CLI 无界面模式](https://antigravity.google/docs/cli/headless/) · [Codex CLI 命令参考](https://developers.openai.com/codex/cli/reference)
