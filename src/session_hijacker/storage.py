import json
from pathlib import Path
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, ValidationError

from session_hijacker.crypto import decrypt_text, encrypt_text
from session_hijacker.errors import BundleNotFoundError
from session_hijacker.file_io import (
    atomic_write_bytes,
    atomic_write_text,
    exclusive_file_lock,
)
from session_hijacker.models import BundleId, HandoffBundle

BUNDLE_DIR = "bundles"
INDEX_FILE = "index.jsonl"
LOCK_FILE = ".lock"


class BundleIndexLine(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    bundle_id: str
    created_at: str
    source_agent: str
    target_agent: str
    source_session_id: str | None
    source_session_title: str | None
    workspace: str


class BundleStore:
    def __init__(self, data_dir: Path, config_dir: Path) -> None:
        self.data_dir: Path = data_dir
        self.config_dir: Path = config_dir

    def save(self, bundle: HandoffBundle) -> BundleId:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        with exclusive_file_lock(self.data_dir / LOCK_FILE):
            atomic_write_bytes(
                self._bundle_path(BundleId(bundle.bundle_id)),
                encrypt_text(self.config_dir, bundle.model_dump_json()),
            )
            lines = [*self._read_index_lines(), self._index_line(bundle)]
            atomic_write_text(
                self.data_dir / INDEX_FILE,
                "".join(f"{line.model_dump_json()}\n" for line in lines),
            )
        return BundleId(bundle.bundle_id)

    def load(self, bundle_id: BundleId) -> HandoffBundle:
        path = self._bundle_path(bundle_id)
        if not path.exists():
            raise BundleNotFoundError(bundle_id=bundle_id)
        decrypted = decrypt_text(self.config_dir, path.read_bytes())
        return HandoffBundle.model_validate_json(decrypted)

    def list_bundle_ids(self) -> tuple[BundleId, ...]:
        return tuple(BundleId(line.bundle_id) for line in self._read_index_lines())

    def index_lines(self) -> tuple[BundleIndexLine, ...]:
        return self._read_index_lines()

    def _bundle_path(self, bundle_id: BundleId) -> Path:
        return self.data_dir / BUNDLE_DIR / f"{bundle_id}.json.fernet"

    def _read_index_lines(self) -> tuple[BundleIndexLine, ...]:
        path = self.data_dir / INDEX_FILE
        try:
            raw_lines = path.read_text("utf-8").splitlines()
        except FileNotFoundError:
            return ()
        parsed: list[BundleIndexLine] = []
        for line in raw_lines:
            try:
                parsed.append(BundleIndexLine.model_validate_json(line))
            except (ValidationError, json.JSONDecodeError):
                continue
        return tuple(parsed)

    def _index_line(self, bundle: HandoffBundle) -> BundleIndexLine:
        return BundleIndexLine(
            bundle_id=bundle.bundle_id,
            created_at=bundle.created_at,
            source_agent=bundle.source_agent.value,
            target_agent=bundle.target_agent.value,
            source_session_id=bundle.source_session.id,
            source_session_title=bundle.source_session.title,
            workspace=bundle.workspace,
        )
