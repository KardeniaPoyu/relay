# Contributing to Relay

The most helpful contributions are reproducible examples of a missed handoff, a CLI compatibility problem, or a workflow that becomes clearer with Relay.

- For an issue, include your OS, Python, Claude Code, Codex CLI and Antigravity CLI versions, the Relay command, and the smallest reproducible example. Redact prompts, diffs, paths, and provider logs that contain sensitive or private material.
- For a pull request, keep the workflow steps, CLI examples, and tests in sync. CLI changes should have an offline regression test.

```sh
python -m unittest discover -s tests -v
python examples/demo.py
```

中文反馈和贡献同样欢迎。提交 issue 时，附上平台、工具版本、命令和最小复现。分享前请清理任务明细及模型日志里的敏感信息。
