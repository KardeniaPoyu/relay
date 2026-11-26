<img src="docs/relay.png" alt="Relay · A Claude Code skill for three-model development" width="100%">

[简体中文](README.md) · [Workflow diagram](skills/relay/assets/workflow.png) · [Skill source](skills/relay/SKILL.md) · [MIT](LICENSE)

**Relay is a Claude Code skill for planning with Gemini, building with Codex, and verifying with Claude.**

1. **Plan in parallel.** Claude starts Gemini in the background and writes its own plan while Gemini runs. Gemini gets the original request and factual project context.
2. **Decide.** Once both plans are complete, Claude checks the facts, reconciles differences, and asks the user to approve the combined plan.
3. **Build.** Codex implements scoped modules in a linked Git worktree. Claude handles the frontend and integration. Gemini can advise on interaction design and copy.
4. **Verify.** Claude checks the diff and runs the tests. PR-based projects can use up to two Codex review rounds before CI.

## Install

You need Claude Code, Python 3.9+, Git, and authenticated Codex and Antigravity (`agy`) CLIs. From the repository root, copy `skills/relay` to `~/.claude/skills/` for personal use, or into your target project's `.claude/skills/`. See the [installation commands](README.md#安装) for Bash and Windows PowerShell.

Open Claude Code in the target repository and run:

```text
/relay Add a background job for billing exports. Get two independent plans first and wait for my approval before building.
```

See the [CLI reference](skills/relay/references/commands.md) for model selection and command examples.

## Contribute

Run `python -m unittest discover -s tests -v`. The tests use simulated model CLIs and temporary Git worktrees and require no model credentials.

Relay's workflow and redrawn diagram are based on [Khazix's original article](https://x.com/i/article/2124679419419860992).
