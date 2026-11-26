<p align="center">
  <img src="docs/relay.en.png" alt="Relay: two independent plans and one approved handoff" width="100%">
</p>

<p align="center">
  <a href="https://github.com/KardeniaPoyu/relay/actions/workflows/tests.yml"><img src="https://github.com/KardeniaPoyu/relay/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-88d7b7" alt="MIT license"></a>
</p>

<p align="center"><a href="README.md">简体中文</a> · <a href="#quick-start">Quick start</a> · <a href="#offline-demo">Offline demo</a> · <a href="docs/workflow.en.png">Workflow diagram</a></p>

**Relay is a Claude Code skill for getting two independent plans before building one.** Claude and Gemini draft in parallel. You approve the combined plan. Codex builds it in a linked Git worktree, and Claude inspects the changes and runs the tests.

Use Relay for architectural changes, new data models, and work with real tradeoffs. Claude can handle small edits directly.

## Quick start

In the repository where you want to use Relay:

```sh
npx skills add KardeniaPoyu/relay --skill relay -a claude-code
```

Then open Claude Code and try:

```text
/relay Move large invoice exports to a background job. Keep the synchronous API working. Get two independent proposals and wait for my approval.
```

Relay needs **Claude Code, Python 3.9+, Git 2.31+**, and signed-in **Codex CLI** and **Antigravity CLI (agy)**. Verify the sessions with `codex login status` and `agy models`. The installer above requires Node.js 22.20+. [Manual installation](docs/install.md)

## How it works

| Handoff | What Relay does |
| --- | --- |
| **Request → independent drafts** | Gemini receives the original request and factual context while Claude writes its own proposal. The comparison command waits for both drafts before exposing them together. |
| **Decision → implementation** | Claude reconciles the facts and gets your approval. Relay records the approved text and its SHA-256 fingerprint, then adds that exact text to the Codex task. Session-bound dispatch checks the approval record and that the worktree belongs to the same repository. |
| **Implementation → acceptance** | Claude checks the actual diff and runs the tests. PR workflows can add up to two Codex code review rounds. |

Session data stays in a local SQLite file outside the repository. The comparison gate controls when the CLI surfaces drafts. Claude confirms your approval from the conversation, and Antigravity governs Gemini's workspace permissions. [CLI reference](skills/relay/references/commands.md)

<details>
<summary>Expand the four-swimlane workflow</summary>

![User request, independent planning, user approval, Codex worktree implementation, and Claude verification](docs/workflow.en.png)

</details>

## Offline demo

Clone the repository and run this with Python and Git. The demo uses fixture proposals and exercises the real session and approval flow without model accounts.

```sh
python examples/demo.py
```

```text
Session initialized.
Gemini draft recorded.
Before Claude's draft: relay: Still waiting for a draft from Claude.
Claude draft recorded.
Comparison written. Claude can now synthesize the two proposals.
```

Claude's fixture proposes deduplication. Gemini's proposes using the existing job worker and expiring files. The combined plan keeps all three.

## Contribute

Report reproducible install, compatibility, or handoff problems. Tests use simulated model CLIs and real Git worktrees on Linux, Windows, and macOS. [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Inspired by Khazix's Claude, GPT, and Gemini workflow. Relay adds the planning session, comparison gate, and approved-plan handoff. [Original post](https://x.com/Khazix0918/status/2124680457623425334)
