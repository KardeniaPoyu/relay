import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "relay" / "scripts"))

import relay


class RelayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="relay-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo with spaces"
        self.repo.mkdir()
        self.brief = self.root / "brief.md"
        self.output = self.root / "answer.md"
        self.git_cli = relay.cli("git")

    def git(self, *args):
        subprocess.run(
            [*self.git_cli, "-C", str(self.repo), *args], check=True, capture_output=True
        )

    def linked_worktree(self):
        self.git("init", "-q")
        (self.repo / "sample.txt").write_text("initial", encoding="utf-8")
        self.git("add", "sample.txt")
        self.git("-c", "user.name=Relay Test", "-c", "user.email=relay@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture")
        worktree = self.root / "linked worktree"
        self.git("worktree", "add", "--detach", str(worktree), "HEAD")
        return worktree

    def invoke(self, mode, brief, *flags, cwd=None, output=None):
        self.brief.write_text(brief, encoding="utf-8")
        return self.invoke_args(
            mode, "--cwd", cwd or self.repo, "--brief", self.brief,
            "--output", output or self.output, *flags,
        )

    def invoke_args(self, *args):
        def cli(name):
            if name == "git":
                return self.git_cli
            return [sys.executable, str(Path(__file__).with_name("fake_cli.py")), name]

        argv = ["relay.py", *(str(arg) for arg in args)]
        with patch.object(relay, "cli", cli), patch.object(sys, "argv", argv):
            with contextlib.redirect_stderr(io.StringIO()) as stderr:
                with contextlib.redirect_stdout(io.StringIO()):
                    code = relay.main()
        return code, stderr.getvalue()

    def assert_success(self, result, expected):
        code, error = result
        self.assertEqual(code, 0, error)
        self.assertEqual(self.output.read_text(encoding="utf-8").strip(), expected)

    def test_plan_sends_the_brief_to_a_fresh_read_only_session(self):
        (self.root / "claude.md").write_text("私有 Claude 草稿", encoding="utf-8")
        result = self.invoke("plan", "诊断任务\n客观背景", "--model", "gemini-test")
        self.assert_success(result, "参考方案")

    def test_copy_uses_a_separate_advisory_prompt(self):
        result = self.invoke("copy", "诊断任务", "--model", "gemini-test")
        self.assert_success(result, "文案建议")

    def test_model_failure_leaves_no_output(self):
        code, _ = self.invoke("plan", "诊断任务\n模拟模型失败", "--model", "gemini-test")
        self.assertEqual(code, 1)
        self.assertFalse(self.output.exists())

    def test_existing_output_is_never_reused(self):
        self.output.write_text("previous", encoding="utf-8")
        code, _ = self.invoke("plan", "诊断任务", "--model", "gemini-test")
        self.assertEqual(code, 1)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "previous")

    def test_implementation_requires_the_root_of_a_linked_worktree(self):
        worktree = self.linked_worktree()
        code, error = self.invoke("implement", "实现任务")
        self.assertEqual(code, 1)
        self.assertIn("linked Git worktree", error)
        nested = worktree / "nested"
        nested.mkdir()
        self.assertEqual(self.invoke("implement", "实现任务", cwd=nested)[0], 1)
        self.assert_success(self.invoke("implement", "实现任务", cwd=worktree), "完成")
        self.assertEqual((worktree / "sample.txt").read_text(), "implemented")
        self.assertEqual((self.repo / "sample.txt").read_text(), "initial")

    def test_review_uses_read_only_and_accepts_xhigh(self):
        self.assert_success(self.invoke("review", "审查任务", "--effort", "xhigh"), "完成")
        self.assertEqual(list(self.repo.iterdir()), [])

    def test_results_stay_outside_the_target_repository(self):
        code, error = self.invoke("review", "审查任务", output=self.repo / "wrong.md")
        self.assertEqual(code, 1)
        self.assertIn("outside --cwd", error)

    def init_session(self, text="诊断任务\n客观背景"):
        self.brief.write_text(text, encoding="utf-8")
        path = self.root / "plan session.sqlite"
        code, error = self.invoke_args("init", "--cwd", self.repo, "--brief", self.brief,
                                       "--session", path)
        self.assertEqual(code, 0, error)
        return path

    def test_comparison_waits_for_both_drafts_and_keeps_the_original_brief(self):
        self.linked_worktree()
        session = self.init_session()
        self.brief.write_text("Edited brief", encoding="utf-8")
        status = self.invoke_args("plan", "--session", session, "--model", "gemini-test")
        self.assertEqual(status, (0, ""))
        status = self.invoke_args("compare", "--session", session, "--output", self.output)
        self.assertIn("Claude", status[1])
        self.assertFalse(self.output.exists())
        status = self.invoke_args("draft", "--session", session, "--brief", self.brief)
        self.assertEqual(status, (0, ""))
        status = self.invoke_args("compare", "--session", session, "--output", self.output)
        self.assertEqual(status, (0, ""))
        packet = self.output.read_text(encoding="utf-8")
        self.assertIn("## Shared brief\n\n诊断任务\n客观背景", packet)
        self.assertIn("## Claude draft\n\nEdited brief", packet)
        self.assertIn("## Gemini draft\n\n参考方案", packet)

    def test_gemini_never_receives_saved_claude_draft(self):
        self.linked_worktree()
        session = self.init_session()
        self.brief.write_text("私有 Claude 草稿", encoding="utf-8")
        self.assertEqual(self.invoke_args("draft", "--session", session, "--brief", self.brief),
                         (0, ""))
        self.assertEqual(self.invoke_args("plan", "--session", session, "--model", "gemini-test"),
                         (0, ""))

    def test_session_dispatch_uses_the_frozen_approved_plan(self):
        worktree = self.linked_worktree()
        session = self.init_session()
        args = ("--session", session)
        result = self.invoke("implement", "实现任务", *args, cwd=worktree)
        self.assertIn("no approved plan", result[1])
        self.assertEqual((worktree / "sample.txt").read_text(), "initial")
        self.assertIn("Claude and Gemini",
                      self.invoke_args("approve", *args, "--brief", self.brief)[1])
        self.assertEqual(self.invoke_args("draft", *args, "--brief", self.brief), (0, ""))
        self.assertEqual(self.invoke_args("plan", *args, "--model", "gemini-test"), (0, ""))
        self.brief.write_text("APPROVED PLAN MARKER", encoding="utf-8")
        self.assertEqual(self.invoke_args("approve", *args, "--brief", self.brief), (0, ""))

        self.assert_success(self.invoke("implement", "实现任务 VERIFY APPROVED PLAN", *args,
                                        cwd=worktree), "完成")
        self.assertEqual((worktree / "sample.txt").read_text(), "implemented")
        self.assertEqual(self.invoke_args("approve", *args, "--brief", self.brief)[0], 1)

    def test_session_rejects_a_worktree_from_another_repo(self):
        self.linked_worktree()
        session = self.init_session()
        self.repo = self.root / "another repo"
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "sample.txt").write_text("another", encoding="utf-8")
        self.git("add", "sample.txt")
        self.git("-c", "user.name=Relay Test", "-c", "user.email=relay@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "Other repo")
        worktree = self.root / "another worktree"
        self.git("worktree", "add", "--detach", str(worktree), "HEAD")
        code, error = self.invoke("implement", "实现任务", "--session", session, cwd=worktree)
        self.assertEqual(code, 1)
        self.assertIn("different repository", error)


if __name__ == "__main__":
    unittest.main()
