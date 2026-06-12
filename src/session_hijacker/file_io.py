import os
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from session_hijacker.errors import StoreLockedError


@contextmanager
def exclusive_file_lock(path: Path) -> Generator[None, None, None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise StoreLockedError(path=path) from exc
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            _ = handle.write(str(os.getpid()))
        yield
    finally:
        path.unlink(missing_ok=True)


def atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_name = ""
    try:
        with tempfile.NamedTemporaryFile(
            "wb",
            delete=False,
            dir=path.parent,
        ) as handle:
            tmp_name = handle.name
            _ = handle.write(content)
        _ = Path(tmp_name).replace(path)
    finally:
        if tmp_name:
            Path(tmp_name).unlink(missing_ok=True)


def atomic_write_text(path: Path, content: str) -> None:
    atomic_write_bytes(path, content.encode("utf-8"))
