from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

HELM_DIR = Path.home() / ".helm"
DB_PATH = HELM_DIR / "tasks.db"
CONFIG_PATH = HELM_DIR / "projects.json"


def init_db() -> None:
    HELM_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS eng_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                source_msg_id TEXT UNIQUE,
                sender TEXT NOT NULL,
                subject TEXT NOT NULL,
                project_key TEXT NOT NULL,
                prompt TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                branch_name TEXT,
                summary TEXT,
                notified INTEGER NOT NULL DEFAULT 0
            )
            """
        )


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Missing {CONFIG_PATH}. Copy projects.example.json there first."
        )
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def enqueue_task(
    source_msg_id: str,
    sender: str,
    subject: str,
    project_key: str,
    prompt: str,
) -> int | None:
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO eng_tasks (created_at, source_msg_id, sender, subject, project_key, prompt)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (now, source_msg_id, sender, subject, project_key, prompt),
        )
        return cur.lastrowid if cur.rowcount else None


def claim_next_task() -> dict | None:
    init_db()
    with sqlite3.connect(DB_PATH, isolation_level=None) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute(
                "SELECT * FROM eng_tasks WHERE status = 'queued' ORDER BY id ASC LIMIT 1"
            ).fetchone()
            if not row:
                conn.execute("COMMIT")
                return None
            conn.execute(
                "UPDATE eng_tasks SET status = 'running' WHERE id = ?",
                (row["id"],),
            )
            conn.execute("COMMIT")
            return dict(row)
        except Exception:
            conn.execute("ROLLBACK")
            raise


def complete_task(task_id: int, status: str, branch_name: str, summary: str) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE eng_tasks SET status = ?, branch_name = ?, summary = ? WHERE id = ?",
            (status, branch_name, summary, task_id),
        )


def get_unnotified_results() -> list[dict]:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM eng_tasks WHERE status IN ('passed', 'failed') AND notified = 0"
        ).fetchall()
        return [dict(r) for r in rows]


def mark_notified(task_id: int) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE eng_tasks SET notified = 1 WHERE id = ?", (task_id,))
