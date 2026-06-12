from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, ValidationError

from session_hijacker.git_state import capture_worktree
from session_hijacker.models import AgentKind, HandoffBundle
from session_hijacker.redaction import redact_text
from session_hijacker.session_builders import (
    CapturedSession,
    RawSessionMessage,
    build_bundle,
)


class CodexIndexLine(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    id: str
    thread_name: str | None = None
    updated_at: str | None = None


class CodexHistoryLine(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    session_id: str | None = None
    text: str
    ts: str | None = None


class HermesJsonSession(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    session_id: str | None = None
    model: str | None = None
    messages: tuple[RawSessionMessage, ...] = ()


@dataclass(frozen=True, slots=True)
class SelectedCodexSession:
    session_id: str | None
    title: str | None


class CodexAdapter:
    def __init__(self, codex_home: Path) -> None:
        self.codex_home: Path = codex_home

    def capture(
        self,
        *,
        target_agent: AgentKind,
        workspace: Path,
        session_id: str | None,
    ) -> HandoffBundle:
        selected = self._select_session(session_id)
        messages = self._history_messages(selected.session_id)
        captured = CapturedSession(
            source_agent=AgentKind.CODEX,
            session_id=selected.session_id,
            title=selected.title,
            messages=messages,
        )
        return build_bundle(
            captured=captured,
            target_agent=target_agent,
            workspace=workspace,
            worktree=capture_worktree(workspace),
        )

    def _select_session(self, session_id: str | None) -> SelectedCodexSession:
        index = self._index_lines()
        if session_id is not None:
            for line in index:
                if line.id == session_id:
                    return SelectedCodexSession(
                        session_id=line.id,
                        title=line.thread_name,
                    )
            return SelectedCodexSession(session_id=session_id, title=None)
        if not index:
            return SelectedCodexSession(session_id=None, title=None)
        latest = sorted(index, key=lambda line: line.updated_at or "")[-1]
        return SelectedCodexSession(session_id=latest.id, title=latest.thread_name)

    def _index_lines(self) -> tuple[CodexIndexLine, ...]:
        return tuple(
            _read_jsonl(self.codex_home / "session_index.jsonl", CodexIndexLine)
        )

    def _history_messages(
        self,
        session_id: str | None,
    ) -> tuple[RawSessionMessage, ...]:
        messages: list[RawSessionMessage] = []
        for line in _read_jsonl(self.codex_home / "history.jsonl", CodexHistoryLine):
            if session_id is None or line.session_id == session_id:
                redacted, _report = redact_text(line.text)
                messages.append(
                    RawSessionMessage(role="user", content=redacted, timestamp=line.ts)
                )
        return tuple(messages[-12:])


class HermesAdapter:
    def __init__(self, hermes_home: Path) -> None:
        self.hermes_home: Path = hermes_home

    def capture(
        self,
        *,
        target_agent: AgentKind,
        workspace: Path,
        session_id: str | None,
    ) -> HandoffBundle:
        session = self._load_session(session_id)
        captured = CapturedSession(
            source_agent=AgentKind.HERMES,
            session_id=session.session_id,
            title=session.model,
            messages=session.messages,
        )
        return build_bundle(
            captured=captured,
            target_agent=target_agent,
            workspace=workspace,
            worktree=capture_worktree(workspace),
        )

    def _load_session(self, session_id: str | None) -> HermesJsonSession:
        files = self._candidate_files(session_id)
        for path in files:
            try:
                return HermesJsonSession.model_validate_json(path.read_text("utf-8"))
            except (FileNotFoundError, ValidationError):
                continue
        return HermesJsonSession(session_id=session_id, messages=())

    def _candidate_files(self, session_id: str | None) -> tuple[Path, ...]:
        session_dir = self.hermes_home / "sessions"
        if session_id is not None:
            return (
                session_dir / f"session_{session_id}.json",
                session_dir / f"{session_id}.json",
            )
        return tuple(
            sorted(
                session_dir.glob("session_*.json"),
                key=lambda path: path.stat().st_mtime,
            )
        )


def _read_jsonl[T: BaseModel](path: Path, model: type[T]) -> tuple[T, ...]:
    try:
        lines = path.read_text("utf-8").splitlines()
    except FileNotFoundError:
        return ()
    parsed: list[T] = []
    for line in lines:
        try:
            parsed.append(model.model_validate_json(line))
        except ValidationError:
            continue
    return tuple(parsed)
