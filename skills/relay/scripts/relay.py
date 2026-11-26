"""Run an independent planning session or a bounded model task."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from session import Session, WorkflowError, fingerprint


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
SESSION_ACTIONS = ("init", "draft", "compare", "approve", "status")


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


def git_paths(cwd):
    result = run(
        cli("git") + ["rev-parse", "--path-format=absolute",
                      "--show-toplevel", "--git-dir", "--git-common-dir"],
        cwd,
        15,
    )
    return tuple(Path(line).resolve() for line in result.splitlines())


def check_worktree(cwd):
    root, git_dir, common_dir = git_paths(cwd)
    if root != cwd or git_dir == common_dir:
        raise WorkflowError("implement requires the root of a linked Git worktree.")
    return common_dir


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
    stream = run(command, args.cwd, timeout + 15, payload)
    results = []
    for line in stream.splitlines():
        if line.strip():
            event = json.loads(line)
            if isinstance(event, dict) and event.get("event") == "result":
                results.append(event.get("result"))
    if len(results) != 1 or not isinstance(results[0], dict) or results[0].get("status") != "SUCCESS":
        raise WorkflowError("Antigravity did not return one successful planning result.")
    return results[0].get("response", "")


def ask_codex(args, prompt, timeout):
    implementing = args.mode == "implement"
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


def brief_text(path):
    if path is None:
        raise WorkflowError("--brief is required.")
    body = path.read_text(encoding="utf-8-sig").strip()
    if not body:
        raise WorkflowError("--brief is empty.")
    return body


def directory(path):
    if path is None:
        raise WorkflowError("--cwd is required.")
    result = path.resolve(strict=True)
    if not result.is_dir():
        raise WorkflowError("--cwd must be a directory.")
    return result


def checked_output(path, cwd):
    if path is None:
        raise WorkflowError("--output is required.")
    result = path.resolve()
    if not result.parent.is_dir() or result.is_relative_to(cwd):
        raise WorkflowError("--output must have an existing parent outside --cwd.")
    if result.exists():
        raise WorkflowError("--output already exists. Use a fresh path.")
    return result


def write_output(path, body):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(body.strip() + "\n")


def session_action(args, session):
    if session is None:
        raise WorkflowError("--session is required.")
    if args.mode == "init":
        cwd = directory(args.cwd)
        root, _, git_dir = git_paths(cwd)
        if root != cwd:
            raise WorkflowError("Set --cwd to the planning checkout root.")
        session.initialize(root, git_dir, brief_text(args.brief))
        print("Session initialized.")
    elif args.mode == "draft":
        session.add("claude", brief_text(args.brief))
        print("Claude draft recorded.")
    elif args.mode == "compare":
        output = checked_output(args.output, session.workspace()["root"])
        write_output(output, session.comparison())
        print("Comparison written. Claude can now synthesize the two proposals.")
    elif args.mode == "approve":
        sha256 = session.approve(brief_text(args.brief))
        print(f"Approved plan recorded. SHA-256: {sha256}")
    else:
        print(json.dumps(session.status(), indent=2))


def model_action(args, session):
    timeout = args.timeout or TIMEOUTS[args.mode]
    staged_plan = args.mode == "plan" and session is not None
    if staged_plan:
        if args.brief or args.output or args.cwd:
            raise WorkflowError("With plan --session, the session supplies the workspace, brief and output.")
        args.cwd = directory(session.workspace()["root"])
        brief = session.request_for_gemini()
    else:
        args.cwd = directory(args.cwd)
        output = checked_output(args.output, args.cwd)
        brief = brief_text(args.brief)

    instructions = INSTRUCTIONS[args.mode]
    if args.mode == "implement":
        git_dir = check_worktree(args.cwd)
        if session is not None:
            approved = session.approved_plan(git_dir)
            print(f"Using approved plan SHA-256: {fingerprint(approved)}")
            instructions += "\n若任务简报和已批准方案冲突，停止并在回执指出冲突。"
            instructions += f"\n\n## 已批准方案\n\n{approved}"
    elif session is not None and not staged_plan:
        raise WorkflowError("--session applies to plan and implement.")

    prompt = f"{instructions}\nUse the language of the task brief.\n\n## 任务材料\n\n{brief}\n"
    if args.mode in {"plan", "copy"}:
        if args.effort:
            raise WorkflowError("--effort is for Codex only.")
        answer = ask_gemini(args, prompt, timeout)
    else:
        answer = ask_codex(args, prompt, timeout)
    if not isinstance(answer, str) or not answer.strip():
        raise WorkflowError("The model returned an empty response.")
    if staged_plan:
        session.add("gemini", answer.strip())
        print("Gemini draft recorded.")
    else:
        write_output(output, answer)
        print("Result written.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=(*SESSION_ACTIONS, *INSTRUCTIONS))
    parser.add_argument("--session", type=Path, help="SQLite session stored outside the target repo")
    parser.add_argument("--cwd", type=Path)
    parser.add_argument("--brief", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--effort", choices=("medium", "high", "xhigh"), help="Codex only")
    parser.add_argument("--timeout", type=int, help="CLI timeout in seconds")
    args = parser.parse_args()
    if args.timeout is not None and args.timeout <= 0:
        parser.error("--timeout must be positive")
    try:
        session = Session(args.session) if args.session is not None else None
        if args.mode in SESSION_ACTIONS:
            session_action(args, session)
        else:
            model_action(args, session)
    except (WorkflowError, OSError, ValueError, KeyError) as exc:
        print(f"relay: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
