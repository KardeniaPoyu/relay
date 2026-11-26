"""Local records for two independent drafts and the approved handoff."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3


class WorkflowError(Exception):
    pass


class Session:
    def __init__(self, path):
        self.path = path.resolve()

    @contextmanager
    def connect(self):
        try:
            connection = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True)
            try:
                with connection:
                    yield connection
            finally:
                connection.close()
        except sqlite3.Error as exc:
            raise WorkflowError(f"Session database: {exc}") from exc

    def initialize(self, workspace, git_dir, request):
        if self.path.is_relative_to(workspace):
            raise WorkflowError("Store the session outside the planning checkout.")
        # Reserve the file exclusively before SQLite initializes it.
        os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        try:
            with self.connect() as db:
                db.execute("CREATE TABLE artifacts (name TEXT PRIMARY KEY, body TEXT NOT NULL)")
                db.executemany("INSERT INTO artifacts VALUES (?, ?)", (
                    ("workspace", json.dumps({"root": str(workspace), "git_dir": str(git_dir)})),
                    ("request", request),
                ))
        except WorkflowError:
            self.path.unlink()
            raise

    def records(self):
        with self.connect() as db:
            return dict(db.execute("SELECT name, body FROM artifacts"))

    def add(self, name, body):
        with self.connect() as db:
            try:
                db.execute("INSERT INTO artifacts VALUES (?, ?)", (name, body))
            except sqlite3.IntegrityError as exc:
                raise WorkflowError(f"The session already contains {name}. Start a new session to revise it.") from exc

    def workspace(self):
        with self.connect() as db:
            body = db.execute("SELECT body FROM artifacts WHERE name = 'workspace'").fetchone()[0]
        return {key: Path(value) for key, value in json.loads(body).items()}

    def request_for_gemini(self):
        with self.connect() as db:
            if db.execute("SELECT 1 FROM artifacts WHERE name = 'gemini'").fetchone():
                raise WorkflowError("The session already contains a Gemini draft.")
            return db.execute("SELECT body FROM artifacts WHERE name = 'request'").fetchone()[0]

    def comparison(self):
        records = self.records()
        require_drafts(records)
        return (
            f"# Independent proposals\n\n## Shared brief\n\n{records['request']}\n\n"
            f"## Claude draft\n\n{records['claude']}\n\n"
            f"## Gemini draft\n\n{records['gemini']}\n\n"
            "## Synthesis checklist\n\n"
            "- Verify disputed claims against the repository.\n"
            "- Record agreements, adopted and rejected ideas, and open tradeoffs.\n"
            "- Write one implementation plan with acceptance criteria.\n"
        )

    def approve(self, plan):
        require_drafts(self.records())
        self.add("approved", plan)
        return fingerprint(plan)

    def approved_plan(self, git_dir):
        records = self.records()
        if Path(json.loads(records["workspace"])["git_dir"]) != git_dir:
            raise WorkflowError("This worktree belongs to a different repository than the session.")
        if "approved" not in records:
            raise WorkflowError("This session has no approved plan. Get user approval and record it first.")
        return records["approved"]

    def status(self):
        records = self.records()
        return {
            "workspace": json.loads(records["workspace"])["root"],
            "claude_draft": "claude" in records,
            "gemini_draft": "gemini" in records,
            "approved_plan_sha256": fingerprint(records["approved"]) if "approved" in records else None,
        }


def require_drafts(records):
    missing = [name.title() for name in ("claude", "gemini") if name not in records]
    if missing:
        raise WorkflowError("Still waiting for a draft from " + " and ".join(missing) + ".")


def fingerprint(plan):
    return hashlib.sha256(plan.encode("utf-8")).hexdigest()
