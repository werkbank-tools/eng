from __future__ import annotations

import threading
import time
import tkinter as tk
from tkinter import scrolledtext

from db import init_db, load_config
from eng_runner import process_once


class HelmEngApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Helm ENG — Local Coding & Verification")
        self.root.geometry("680x440")
        self.root.configure(bg="#0B132B")
        self._run_lock = threading.Lock()

        header = tk.Label(
            root,
            text="HELM ENG  |  Local Coding + Test Runner",
            fg="#D4AF37",
            bg="#0B132B",
            font=("Helvetica", 14, "bold"),
        )
        header.pack(pady=(14, 6))

        self.status_var = tk.StringVar(value="Status: Watching ~/.helm/tasks.db ...")
        status_lbl = tk.Label(
            root,
            textvariable=self.status_var,
            fg="#E2E8F0",
            bg="#0B132B",
            font=("Helvetica", 11),
        )
        status_lbl.pack(pady=(0, 8))

        self.log_box = scrolledtext.ScrolledText(
            root,
            width=80,
            height=20,
            bg="#111C3D",
            fg="#F8FAFC",
            font=("Menlo", 11),
        )
        self.log_box.pack(padx=14, pady=8, fill=tk.BOTH, expand=True)

        btn_frame = tk.Frame(root, bg="#0B132B")
        btn_frame.pack(pady=8)
        tk.Button(
            btn_frame,
            text="Run Next Queued Task Now",
            command=self.trigger_now,
        ).pack(side=tk.LEFT, padx=6)

        init_db()
        self.log("Helm ENG initialized. Connected to local SQLite queue (~/.helm/tasks.db).")
        try:
            cfg = load_config()
            self.log(
                f"Loaded {len(cfg['projects'])} project(s). Agent runtime: {cfg.get('agent_cli', 'goose')}."
            )
        except Exception as exc:
            self.log(f"Setup notice: {exc}")

        threading.Thread(target=self.worker_loop, daemon=True).start()

    def log(self, text: str) -> None:
        def _append() -> None:
            self.log_box.insert(tk.END, f"{text}\n")
            self.log_box.see(tk.END)

        self.root.after(0, _append)

    def set_status(self, text: str) -> None:
        self.root.after(0, lambda: self.status_var.set(text))

    def trigger_now(self) -> None:
        threading.Thread(target=self.run_single, daemon=True).start()

    def run_single(self) -> None:
        if not self._run_lock.acquire(blocking=False):
            self.log("A task is already running.")
            return
        try:
            self.set_status("Status: Executing task...")
            result = process_once()
            if result:
                self.log(f"--- Completed Run ---\n{result}\n")
            else:
                self.log("Queue empty.")
        except Exception as exc:
            self.log(f"Run error: {exc}")
        finally:
            self.set_status("Status: Watching ~/.helm/tasks.db ...")
            self._run_lock.release()

    def worker_loop(self) -> None:
        while True:
            if self._run_lock.acquire(blocking=False):
                try:
                    result = process_once()
                    if result:
                        self.log(f"--- Completed Run ---\n{result}\n")
                except Exception as exc:
                    self.log(f"Worker error: {exc}")
                finally:
                    self._run_lock.release()
            time.sleep(5)


if __name__ == "__main__":
    app_root = tk.Tk()
    HelmEngApp(app_root)
    app_root.mainloop()
