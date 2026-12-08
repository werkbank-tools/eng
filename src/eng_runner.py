from __future__ import annotations

import subprocess
from pathlib import Path

from db import claim_next_task, complete_task, load_config


def run_cmd(
    cmd: list[str] | str,
    cwd: Path,
    shell: bool = False,
    timeout: int = 600,
) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        shell=shell,
        text=True,
        capture_output=True,
        timeout=timeout,
    )
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return proc.returncode, output.strip()


def invoke_coding_agent(
    agent_cli: str, instruction: str, repo_path: Path
) -> tuple[int, str]:
    if agent_cli == "opencode":
        return run_cmd(["opencode", "run", instruction], cwd=repo_path)
    # Default: Goose CLI headless session (uses configured local Ollama or API provider + Playwright MCP)
    return run_cmd(["goose", "run", "--text", instruction], cwd=repo_path)


def execute_task(task: dict) -> str:
    cfg = load_config()
    project = cfg["projects"].get(task["project_key"])
    if not project:
        complete_task(
            task["id"], "failed", "", f"Unknown project key: {task['project_key']}"
        )
        return f"Task #{task['id']} failed: unknown project."

    repo_path = Path(project["path"]).expanduser()
    if not repo_path.exists():
        msg = f"Repository path not found: {repo_path}"
        complete_task(task["id"], "failed", "", msg)
        return f"Task #{task['id']} failed: {msg}"

    base_branch = project.get("default_branch", "main")
    verify_cmd = project.get("verify_cmd", "")
    agent_cli = cfg.get("agent_cli", "goose")
    branch_name = f"helm-eng/task-{task['id']}"

    # 1. Isolate work on a clean branch (never touch main directly)
    run_cmd(["git", "checkout", base_branch], cwd=repo_path)
    run_cmd(["git", "checkout", "-B", branch_name], cwd=repo_path)

    # 2. Build step: ask coding agent to implement fix & update the project's test checks
    build_prompt = (
        f"You are Helm ENG running locally on {repo_path.name}. "
        f"Implement the following task cleanly without pushing to remote:\n\n{task['prompt']}\n\n"
        "If UI or user flows are affected, verify with Playwright."
    )
    code, agent_out = invoke_coding_agent(agent_cli, build_prompt, repo_path)

    # 3. Verify step: run deterministic test command, with 1 self-heal retry
    verify_passed = True
    verify_out = "No verify_cmd configured."
    if verify_cmd:
        v_code, verify_out = run_cmd(verify_cmd, cwd=repo_path, shell=True)
        if v_code != 0:
            heal_prompt = (
                f"Verification failed with output:\n{verify_out[-3000:]}\n\n"
                "Fix the root cause and ensure all tests pass."
            )
            invoke_coding_agent(agent_cli, heal_prompt, repo_path)
            v_code, verify_out = run_cmd(verify_cmd, cwd=repo_path, shell=True)
            verify_passed = v_code == 0

    # 4. Stage & commit changes locally on the feature branch
    run_cmd(["git", "add", "-A"], cwd=repo_path)
    run_cmd(
        ["git", "commit", "-m", f"Helm ENG #{task['id']}: {task['subject'][:60]}"],
        cwd=repo_path,
    )
    _, diff_stat = run_cmd(
        ["git", "diff", f"{base_branch}..{branch_name}", "--stat"], cwd=repo_path
    )

    status = "passed" if (code == 0 and verify_passed) else "failed"
    summary = (
        f"Status: {status.upper()}\n"
        f"Branch: {branch_name}\n"
        f"Diff Stat:\n{diff_stat or 'No file changes'}\n\n"
        f"Verification Output (tail):\n{verify_out[-1200:]}"
    )
    complete_task(task["id"], status, branch_name, summary)
    return summary


def process_once() -> str | None:
    task = claim_next_task()
    if not task:
        return None
    return execute_task(task)
