"""Run a Relay session with two fixture proposals and no model accounts."""

import contextlib
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "relay" / "scripts"))

import relay


def command(mode, session, **options):
    args = ["relay.py", mode, "--session", str(session)]
    for key, value in options.items():
        args.extend(["--" + key, str(value)])
    with patch.object(sys, "argv", args), contextlib.redirect_stderr(StringIO()) as errors:
        result = relay.main()
    return result, errors.getvalue().strip()


def step(mode, session, **options):
    code, error = command(mode, session, **options)
    if code:
        raise SystemExit(error)


def main():
    print("Relay demo | fixture models, real session and approval gate\n")
    with tempfile.TemporaryDirectory(prefix="relay-demo-") as folder:
        root = Path(folder)
        repo = root / "demo-repo"
        repo.mkdir()
        subprocess.run([*relay.cli("git"), "init", "-q", str(repo)], check=True)
        session = root / "relay.sqlite"
        brief = root / "request.md"
        brief.write_text(
            "Export large invoices without blocking the request.\n"
            "The example app already has a database and a scheduled worker.\n", encoding="utf-8"
        )
        step("init", session, cwd=repo, brief=brief)

        advice = "Use the existing worker. Expire files after seven days and retry failed exports."
        with patch.object(relay, "ask_gemini", return_value=advice):
            step("plan", session, model="gemini-demo")
        packet = root / "comparison.md"
        code, error = command("compare", session, output=packet)
        if code != 1 or packet.exists():
            raise SystemExit("The comparison was shown before Claude recorded a draft.")
        print(f"Before Claude's draft: {error}")

        draft = root / "claude.md"
        draft.write_text("Queue each export with a stable request key to prevent duplicate jobs.\n",
                         encoding="utf-8")
        step("draft", session, brief=draft)
        step("compare", session, output=packet)
        print("\n" + packet.read_text(encoding="utf-8"))

        plan = root / "decided.md"
        plan.write_text("Use the existing worker, deduplicate requests, and delete exports after seven days.\n",
                        encoding="utf-8")
        worker = root / "codex-worktree"
        git = [*relay.cli("git"), "-C", str(repo)]
        subprocess.run([*git, "-c", "user.name=Relay Demo", "-c", "user.email=relay@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "Example"],
                       check=True)
        subprocess.run([*git, "worktree", "add", "--quiet", "--detach", str(worker), "HEAD"], check=True)
        handoff = root / "handoff.md"
        options = {"cwd": worker, "brief": brief, "output": handoff}
        code, error = command("implement", session, **options)
        if code != 1 or "no approved plan" not in error or handoff.exists():
            raise SystemExit("Implementation was not blocked before approval.")
        print(f"Before approval: {error}")

        print("Recording fixture approval.")
        step("approve", session, brief=plan)
        step("status", session)
        with patch.object(relay, "ask_codex", return_value="Simulated implementation.") as codex:
            step("implement", session, **options)
        approved_text = plan.read_text(encoding="utf-8").strip()
        if approved_text not in codex.call_args.args[1]:
            raise SystemExit("The worktree handoff omitted the approved plan.")
        print("Mock Codex received the approved plan. No provider calls were made.")


if __name__ == "__main__":
    main()
