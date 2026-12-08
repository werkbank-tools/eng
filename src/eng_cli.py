"""Helm ENG command line: queue a task, list the queue, or use the email bridge.

Usage:
  python3 eng_cli.py add <project_key> "<subject>" "<what to build or fix>"
  python3 eng_cli.py list
  python3 eng_cli.py poll      # read [ENG] mails from the owner (needs HELM_EMAIL_* env vars)
  python3 eng_cli.py report    # mail finished results back to the owner
"""
from __future__ import annotations

import sqlite3
import sys
import uuid

import db


def cmd_add(args: list[str]) -> int:
    if len(args) != 3:
        print(__doc__)
        return 2
    project_key, subject, prompt = args
    cfg = db.load_config()
    if project_key not in cfg["projects"]:
        print(f"Unknown project '{project_key}'. Known: {', '.join(cfg['projects'])}")
        return 1
    task_id = db.enqueue_task(f"cli-{uuid.uuid4()}", "local", subject, project_key, prompt)
    print(f"Queued task #{task_id} for {project_key}.")
    return 0


def cmd_list() -> int:
    db.init_db()
    with sqlite3.connect(db.DB_PATH) as conn:
        for row in conn.execute(
            "SELECT id, status, project_key, subject, COALESCE(branch_name,'') FROM eng_tasks ORDER BY id"
        ):
            print("\t".join(str(c) for c in row))
    return 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "add":
        return cmd_add(rest)
    if cmd == "list":
        return cmd_list()
    if cmd == "poll":
        import email_bridge
        print(f"Queued {email_bridge.poll_inbox_for_eng_tasks()} task(s) from email.")
        return 0
    if cmd == "report":
        import email_bridge
        print(f"Sent {email_bridge.send_completed_reports()} report(s).")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
