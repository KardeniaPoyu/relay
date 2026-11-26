# Install Relay · 安装

Relay runs in Claude Code. Start with the [quick install](../README.en.md#quick-start), or clone the repository and copy the skill folder yourself.

Relay 在 Claude Code 里运行。可以用 [快速安装](../README.md#快速开始)，也可以克隆仓库后复制 Skill。

```sh
git clone https://github.com/KardeniaPoyu/relay.git
cd relay
```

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

For a project-only install, copy `skills/relay` into the target project's `.claude/skills/`. Open Claude Code in the target repository and try `/relay`. If the skill does not appear in an existing session, open a new one.

只在单个项目使用时，把 `skills/relay` 复制到目标项目的 `.claude/skills/`。在目标仓库打开 Claude Code，输入 `/relay`。现有会话没有识别到时，新开一个会话。

[CLI reference · 调用说明](../skills/relay/references/commands.md)
