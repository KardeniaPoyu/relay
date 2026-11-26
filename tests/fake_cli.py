"""Subprocess double for the two model CLIs."""

import json
from pathlib import Path
import sys


def option(args, name):
    return args[args.index(name) + 1]


def gemini(args, payload):
    assert option(args, "--mode") == "plan"
    assert option(args, "--input-format") == "stream-json"
    assert option(args, "--output-format") == "stream-json"
    assert "--disable-slash-commands" in args and "--sandbox" in args
    event = json.loads(payload)
    assert event["event"] == "user"
    prompt = event["message"]["content"]
    assert "诊断任务" in prompt
    assert "私有 Claude 草稿" not in prompt
    label = "文案建议" if "界面文案与交互顾问" in prompt else "参考方案"
    result = {"status": "FAILURE"} if "模拟模型失败" in prompt else {
        "status": "SUCCESS",
        "response": label,
    }
    print(json.dumps({"event": "init"}))
    print(json.dumps({"event": "result", "result": result}))


def codex(args, prompt):
    assert args[0] == "exec" and args[-1] == "-"
    assert option(args, "--ask-for-approval") == "never"
    assert "sandbox_workspace_write.network_access=false" in args
    if "实现任务" in prompt:
        assert option(args, "--sandbox") == "workspace-write"
        if "VERIFY APPROVED PLAN" in prompt:
            assert "## 已批准方案\n\nAPPROVED PLAN MARKER" in prompt
        Path("sample.txt").write_text("implemented", encoding="utf-8")
    else:
        assert option(args, "--sandbox") == "read-only"
        assert 'model_reasoning_effort="xhigh"' in args
    Path(option(args, "--output-last-message")).write_text("完成", encoding="utf-8")


if __name__ == "__main__":
    provider, *arguments = sys.argv[1:]
    incoming = sys.stdin.buffer.read().decode("utf-8")
    {"agy": gemini, "codex": codex}[provider](arguments, incoming)
