"""Run one bounded Gemini or Codex task for Claude Code."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


INSTRUCTIONS = {
    "plan": """你是独立的方案顾问。根据下面的原始需求和客观背景，用只读文件工具核对必要的项目事实。
不运行终端命令、不改文件、不进入实现。给出首选方案、备选及取舍、实施步骤、风险和验收方法。
把已核实事实与假设分别标明；已核实事实尽量给出项目路径作为依据。直接输出方案正文。""",
    "copy": """你是界面文案与交互顾问。可用只读文件工具核实项目实际能力。
不运行终端命令、不改文件。给出可直接替换的文案、建议改动的交互及理由。
说明哪些建议依赖尚未核实的产品能力。直接输出建议。""",
    "implement": """按已批准的任务简报实现，只修改允许路径。从当前 worktree 的实际状态出发，保留已有改动。
不改验收条件，不提交、不推送、不发布，不新增任务未授权的依赖。
能运行的本地检查就运行。回执包括改动路径、检查结果、未完成事项和假设。""",
    "review": """只读审查简报指定的最终改动和相关上下文，核实发现的触发条件。不要修改代码。
仅把有明确触发路径且可能误算资金、丢失数据、越权、误发消息或破坏发布的问题标为「阻断」。
其余发现标为「建议」。每项写出位置、触发条件和后果。没有阻断时明示；无法读全时写明审查不完整。""",
}
TIMEOUTS = {"plan": 600, "copy": 600, "implement": 1200, "review": 600}
CODEX_MODELS = {"implement": "gpt-6.2-astra", "review": "gpt-6.2-sol"}


class WorkflowError(Exception):
    pass


def cli(name):
    path = shutil.which(name)
    if not path:
        raise WorkflowError(f"{name} is not on PATH.")
    if os.name != "nt" or Path(path).suffix.lower() not in {".cmd", ".bat", ".ps1"}:
        return [path]

    # Invoke the official npm entry point directly, with no command-shell expansion.
    if name == "codex":
        shim_dir = Path(path).parent
        entry = shim_dir / "node_modules" / "@openai" / "codex" / "bin" / "codex.js"
        bundled_node = shim_dir / "node.exe"
        node = str(bundled_node) if bundled_node.is_file() else shutil.which("node.exe")
        if entry.is_file() and node:
            return [node, str(entry)]
    raise WorkflowError(f"Put the native {name} executable on PATH instead of a shell shim.")


def run(command, cwd, timeout, payload=None):
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            input=payload,
            stdin=subprocess.DEVNULL if payload is None else None,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise WorkflowError(f"{Path(command[0]).name} timed out.") from exc
    if result.returncode:
        stderr = result.stderr.decode("utf-8", errors="replace").strip().splitlines()
        detail = stderr[-1][:300] if stderr else "Check CLI setup, login and model availability."
        raise WorkflowError(f"{Path(command[0]).name} exited {result.returncode}. {detail}")
    return result.stdout.decode("utf-8")


def check_worktree(cwd):
    result = run(
        cli("git") + ["rev-parse", "--path-format=absolute",
                      "--show-toplevel", "--git-dir", "--git-common-dir"],
        cwd,
        15,
    )
    root, git_dir, common_dir = (Path(line).resolve() for line in result.splitlines())
    if root != cwd or git_dir == common_dir:
        raise WorkflowError("implement requires the root of a linked Git worktree.")


def ask_gemini(args, prompt, timeout):
    if not args.model or not re.match(r"^gemini(?:[-\s]|$)", args.model, re.IGNORECASE):
        raise WorkflowError("Set --model to a Gemini model listed by agy models.")
    command = cli("agy") + [
        "--input-format", "stream-json", "--output-format", "stream-json",
        "--mode", "plan", "--sandbox", "--disable-slash-commands",
        f"--model={args.model}", "--print-timeout", f"{timeout}s",
    ]
    event = {"event": "user", "message": {"content": prompt}}
    payload = (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")
    events = [json.loads(line) for line in run(command, args.cwd, timeout + 15, payload).splitlines()
              if line.strip()]
    results = [event["result"] for event in events if event.get("event") == "result"]
    if len(results) != 1 or results[0].get("status") != "SUCCESS":
        raise WorkflowError("Antigravity did not return one successful planning result.")
    return results[0].get("response", "")


def ask_codex(args, prompt, timeout):
    implementing = args.mode == "implement"
    if implementing:
        check_worktree(args.cwd)
    effort = args.effort or ("xhigh" if implementing else "high")
    with tempfile.TemporaryDirectory(prefix="relay-codex-") as temp:
        result = Path(temp) / "result.md"
        command = cli("codex") + [
            "exec", "--cd", str(args.cwd),
            "--sandbox", "workspace-write" if implementing else "read-only",
            "--ask-for-approval", "never", "--ignore-user-config", "--ephemeral",
            "--config", "sandbox_workspace_write.network_access=false",
            "--config", 'web_search="disabled"',
            "--config", f'model_reasoning_effort="{effort}"',
            f"--model={args.model or CODEX_MODELS[args.mode]}",
            "--color", "never", "--output-last-message", str(result), "-",
        ]
        run(command, args.cwd, timeout, prompt.encode("utf-8"))
        if not result.is_file():
            raise WorkflowError("Codex did not write a final message.")
        return result.read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=INSTRUCTIONS)
    parser.add_argument("--cwd", required=True, type=Path)
    parser.add_argument("--brief", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--model")
    parser.add_argument("--effort", choices=("medium", "high", "xhigh"), help="Codex only")
    parser.add_argument("--timeout", type=int, help="CLI timeout in seconds")
    args = parser.parse_args()
    if args.timeout is not None and args.timeout <= 0:
        parser.error("--timeout must be positive")
    timeout = args.timeout or TIMEOUTS[args.mode]
    try:
        args.cwd = args.cwd.resolve(strict=True)
        if not args.cwd.is_dir():
            raise WorkflowError("--cwd must be a directory.")
        output = args.output.resolve()
        if not output.parent.is_dir() or output.is_relative_to(args.cwd):
            raise WorkflowError("--output must have an existing parent outside --cwd.")
        if output.exists():
            raise WorkflowError("--output already exists. Use a fresh path.")
        brief = args.brief.read_text(encoding="utf-8-sig").strip()
        if not brief:
            raise WorkflowError("--brief is empty.")
        prompt = f"{INSTRUCTIONS[args.mode]}\n\n## 任务材料\n\n{brief}\n"
        if args.mode in {"plan", "copy"}:
            if args.effort:
                raise WorkflowError("--effort is for Codex only.")
            answer = ask_gemini(args, prompt, timeout)
        else:
            answer = ask_codex(args, prompt, timeout)
        if not isinstance(answer, str) or not answer.strip():
            raise WorkflowError("The model returned an empty response.")
        with output.open("x", encoding="utf-8") as stream:
            stream.write(answer.strip() + "\n")
        print("Result written.")
    except (WorkflowError, OSError, ValueError, KeyError) as exc:
        print(f"relay: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
