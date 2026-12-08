from __future__ import annotations

import email
import imaplib
import os
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr

from db import enqueue_task, get_unnotified_results, load_config, mark_notified

IMAP_HOST = os.environ.get("HELM_IMAP_HOST", "imap.gmail.com")
SMTP_HOST = os.environ.get("HELM_SMTP_HOST", "smtp.gmail.com")
EMAIL_USER = os.environ.get("HELM_EMAIL_USER", "")
EMAIL_PASS = os.environ.get("HELM_EMAIL_APP_PASSWORD", "")


def _require_credentials() -> tuple[str, str]:
    user = EMAIL_USER or os.environ.get("HELM_EMAIL_USER", "")
    password = EMAIL_PASS or os.environ.get("HELM_EMAIL_APP_PASSWORD", "")
    if not user or not password:
        raise RuntimeError(
            "Missing HELM_EMAIL_USER or HELM_EMAIL_APP_PASSWORD environment variables."
        )
    return user, password


def resolve_project(text: str, projects: dict) -> str:
    lower = text.lower()
    for key in projects:
        if key.lower() in lower:
            return key
    return next(iter(projects.keys()))


def poll_inbox_for_eng_tasks() -> int:
    user, password = _require_credentials()
    cfg = load_config()
    owner = cfg["owner_email"].lower()
    added = 0

    with imaplib.IMAP4_SSL(IMAP_HOST) as mail:
        mail.login(user, password)
        mail.select("INBOX")
        _, data = mail.search(None, '(UNSEEN SUBJECT "[ENG]")')
        for num in data[0].split():
            _, msg_data = mail.fetch(num, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])
            sender = parseaddr(msg.get("From", ""))[1].lower()

            # Security gate: only the verified owner can trigger local code execution
            if sender != owner:
                continue

            subject = msg.get("Subject", "ENG Task")
            msg_id = msg.get("Message-ID", num.decode())
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode(errors="ignore")
                            break
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode(errors="ignore")

            project_key = resolve_project(f"{subject}\n{body}", cfg["projects"])
            task_id = enqueue_task(msg_id, sender, subject, project_key, body.strip())
            if task_id:
                added += 1
    return added


def send_completed_reports() -> int:
    user, password = _require_credentials()
    sent = 0
    for row in get_unnotified_results():
        reply = EmailMessage()
        reply["From"] = user
        reply["To"] = row["sender"]
        reply["Subject"] = f"Re: {row['subject']} [{row['status'].upper()}]"
        if row["source_msg_id"]:
            reply["In-Reply-To"] = row["source_msg_id"]
        reply.set_content(
            f"Helm ENG finished task #{row['id']} on project '{row['project_key']}'.\n\n"
            f"{row['summary']}\n\n"
            "Review locally and merge when ready."
        )
        with smtplib.SMTP_SSL(SMTP_HOST, 465) as smtp:
            smtp.login(user, password)
            smtp.send_message(reply)
        mark_notified(row["id"])
        sent += 1
    return sent
