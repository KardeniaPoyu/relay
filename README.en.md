<p align="center">
  <img src="docs/relay.en.png" alt="Relay · A Claude Code skill for three-model collaboration" width="100%">
</p>

<p align="center">
  <a href="README.md">简体中文</a> ·
  <a href="docs/workflow.en.png">Workflow diagram</a> ·
  <a href="skills/relay/SKILL.md">Skill source</a> ·
  <a href="skills/relay/references/commands.md">CLI reference</a> ·
  <a href="LICENSE">MIT License</a>
</p>

**Relay is a Claude Code skill where Claude leads and verifies, Gemini plans in parallel, and Codex builds and reviews in isolation.**

Use Relay for architecture changes, data modeling, and large features with clear module boundaries. For small edits or local styling fixes, let Claude edit directly.

## Key Guardrails

- **Isolated parallel planning.** Claude starts Gemini in the background and drafts its own plan while Gemini runs. Gemini receives only the original user prompt and factual project context, never Claude's draft or prior reasoning.
- **Fact-checked synthesis.** Once both plans finish, Claude checks disagreements against the codebase, presents one combined proposal with tradeoffs, and waits for user approval before building.
- **Worktree isolation.** `relay.py implement` verifies that `--cwd` is the root of a linked Git worktree, disables network access and web search, and writes its report outside the repository.
- **Hands-on verification.** Claude inspects every diff, runs the test suite, and exercises the real entrypoint. PR-based repositories can run up to two read-only Codex review rounds before CI.

## How It Works

| Phase | What happens |
| --- | --- |
| **1. Plan in parallel** | Claude inspects relevant code and constraints, launches Gemini `plan` (read-only) in the background, and writes its own plan concurrently. |
| **2. Synthesize & approve** | Claude fact-checks both plans against the repo, combines them into one proposal with open tradeoffs, and asks the user to sign off. |
| **3. Design & build** | Claude leads UI design, defines interfaces and check commands, and dispatches scoped backend modules to Codex in a linked Git worktree. For full-page UI or core interactions, Gemini `copy` can run an optional read-only review. |
| **4. Verify & ship** | Claude integrates the worktree diff and runs the tests. On PR-based repos, Codex can run up to two `review` rounds before CI, merge, and release. |

<details>
<summary>Expand four-swimlane workflow diagram</summary>

![Relay three-model workflow diagram showing parallel planning by Claude and Gemini, user sign-off, isolated Codex worktree implementation, and Claude verification](docs/workflow.en.png)

</details>

## Install

### Prerequisites

- **Claude Code**, **Python 3.9+**, and **Git 2.31+** (`implement` uses `--path-format=absolute` to verify linked worktrees).
- Authenticated **Codex CLI** and **Antigravity CLI (`agy`)**. Verify both before running Relay:

```sh
codex login status
agy models
```

### Copy the Skill

From the repository root, copy `skills/relay` into your personal Claude Code skills directory:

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

To enable Relay for a single project only, copy `skills/relay` into that repository's `.claude/skills/` directory instead.

## Quick Start

Open Claude Code inside your target repository and invoke `/relay`:

```text
/relay Add a background job for billing exports. Draft two independent plans first and wait for my approval before building.
```

Relay returns a synthesized plan highlighting consensus, rejected options, and decisions that need your input. After you approve, Claude dispatches scoped modules to Codex and reports verified test results at the end.

See the [CLI reference](skills/relay/references/commands.md) for script flags, default models, timeout settings, and manual invocations.

## Repository Layout

```text
.
├── docs/                           # Hero banners and English workflow diagram
├── skills/relay/
│   ├── SKILL.md                    # Core Claude Code skill instructions
│   ├── assets/workflow.png         # Chinese four-swimlane workflow diagram
│   ├── references/commands.md      # CLI flags and subcommand reference
│   └── scripts/relay.py            # Cross-platform runner wrapping agy and codex
└── tests/                          # Unit tests with fake CLIs and temporary Git worktrees
```

## Development

```sh
python -m unittest discover -s tests -v
```

The test suite uses `tests/fake_cli.py` to simulate both model CLIs and creates temporary Git worktrees to verify isolation rules. No model credentials are required.

## Credits

The workflow originates from Khazix ([@Khazix0918](https://x.com/Khazix0918)). Relay provides an independent cross-platform script implementation and redrawn swimlane diagrams. [Read the original article](https://x.com/i/article/2124679419419860992)
