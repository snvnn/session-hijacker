import hashlib
import subprocess
from pathlib import Path
from typing import Final

from session_hijacker.models import WorktreeSnapshot

STATUS_PATH_OFFSET: Final = 3


def capture_worktree(workspace: Path) -> WorktreeSnapshot:
    root = _git_stdout(workspace, ("rev-parse", "--show-toplevel"))
    branch = _git_stdout(workspace, ("branch", "--show-current"))
    head = _git_stdout(workspace, ("rev-parse", "--short", "HEAD"))
    status = _git_stdout(workspace, ("status", "--short"))
    diff = _git_stdout(workspace, ("diff", "--binary"))
    changed = tuple(
        line[STATUS_PATH_OFFSET:]
        for line in status.splitlines()
        if len(line) > STATUS_PATH_OFFSET
    )
    return WorktreeSnapshot(
        workspace=str(workspace),
        git_root=root or None,
        branch=branch or None,
        head=head or None,
        dirty=bool(status),
        changed_files=changed,
        diff_hash=hashlib.sha256(diff.encode("utf-8")).hexdigest() if diff else None,
    )


def _git_stdout(workspace: Path, args: tuple[str, ...]) -> str:
    try:
        result = subprocess.run(
            ("git", *args),
            cwd=workspace,
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()
