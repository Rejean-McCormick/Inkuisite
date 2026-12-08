"""SQLite attempt store. One submission, explicit release, append-only review log."""
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
from .common import canonical, loads, require, digest
from .exams import student_exam
from .grading import grade, student_result


class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS attempts (
                    id TEXT PRIMARY KEY, exam TEXT NOT NULL, attempt TEXT,
                    result TEXT, released INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS audit (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT, attempt_id TEXT NOT NULL,
                    event TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def log(db, attempt_id, event, payload):
        db.execute("INSERT INTO audit(attempt_id,event,payload,created_at) VALUES(?,?,?,?)",
                   (attempt_id, event, canonical(payload), datetime.now(timezone.utc).isoformat()))

    def create(self, exam, *, transaction=None):
        public = student_exam(exam)
        token = secrets.token_urlsafe(32)
        def save(db):
            db.execute("INSERT INTO attempts(id,exam,created_at) VALUES(?,?,?)",
                       (token, canonical(exam), datetime.now(timezone.utc).isoformat()))
            self.log(db, token, "created", {"exam_digest": exam["exam_digest"]})
        if transaction is None:
            with self.connect() as db:
                save(db)
        else:
            save(transaction)
        return {"attempt_id": token, "exam": public}

    @staticmethod
    def row(db, token):
        row = db.execute("SELECT * FROM attempts WHERE id=?", (token,)).fetchone()
        require(row is not None, "Tentative introuvable")
        return row

    def submit(self, token, attempt):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self.row(db, token)
            if row["attempt"] is not None:
                require(loads(row["attempt"]) == attempt, "Tentative déjà remise; modification interdite")
                return student_result(loads(row["result"]), bool(row["released"]))
            exam = loads(row["exam"])
            result = grade(exam, attempt)
            released = exam["blueprint"]["feedback_policy"] == "immediate"
            db.execute("UPDATE attempts SET attempt=?,result=?,released=? WHERE id=?",
                       (canonical(attempt), canonical(result), int(released), token))
            self.log(db, token, "submitted", {"attempt_digest": digest(attempt), "result_digest": result["result_digest"]})
        return student_result(result, released)

    def public_result(self, token):
        with self.connect() as db:
            row = self.row(db, token)
            require(row["result"] is not None, "Tentative non remise")
            return student_result(loads(row["result"]), bool(row["released"]))

    def review(self, token, reviews, expected_result=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self.row(db, token)
            require(row["attempt"] is not None, "Tentative non remise")
            if expected_result is not None:
                require(loads(row["result"])["result_digest"] == expected_result,
                        "Le résultat a changé; rechargez la tentative")
            result = grade(loads(row["exam"]), loads(row["attempt"]), reviews)
            # New human decision must be explicitly released, including immediate-mode exams.
            db.execute("UPDATE attempts SET result=?,released=0 WHERE id=?", (canonical(result), token))
            self.log(db, token, "reviewed", {"reviews": reviews, "result_digest": result["result_digest"]})
        return result

    def release(self, token, reviewer, expected_result=None, *, require_complete=False):
        from .validation import text
        text(reviewer, "reviewer")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self.row(db, token)
            require(row["result"] is not None, "Tentative non remise")
            result = loads(row["result"])
            if expected_result is not None:
                require(result["result_digest"] == expected_result,
                        "Le résultat a changé; rechargez la tentative")
            if require_complete:
                require(result["pending_count"] == 0, "Revue humaine incomplète")
            if expected_result is not None and row["released"]:
                return
            db.execute("UPDATE attempts SET released=1 WHERE id=?", (token,))
            self.log(db, token, "released", {"reviewer": reviewer, "result_digest": result["result_digest"]})

    def inspect(self, token):
        with self.connect() as db:
            row = dict(self.row(db, token))
            for key in ("exam", "attempt", "result"):
                row[key] = loads(row[key]) if row[key] else None
            row["audit"] = [dict(r) for r in db.execute("SELECT * FROM audit WHERE attempt_id=? ORDER BY seq", (token,))]
            return row

    def list_attempts(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT id,created_at,released,attempt IS NOT NULL AS submitted FROM attempts ORDER BY created_at DESC")]
