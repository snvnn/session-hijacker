from enum import StrEnum, unique
from typing import ClassVar, Final, NewType

from pydantic import BaseModel, ConfigDict

BundleId = NewType("BundleId", str)
SessionId = NewType("SessionId", str)

type JsonScalar = str | int | float | bool | None
type JsonValue = JsonScalar | list["JsonValue"] | dict[str, "JsonValue"]
type JsonObject = dict[str, JsonValue]

SCHEMA_VERSION: Final = 1


@unique
class AgentKind(StrEnum):
    CODEX = "codex"
    HERMES = "hermes"


@unique
class ResumeMode(StrEnum):
    PROMPT = "prompt"
    HERMES_IMPORT = "hermes-import"


class SessionMessage(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    role: str
    content: str
    timestamp: str | None = None


class ConversationDigest(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    title: str | None = None
    summary: str
    recent_messages: tuple[SessionMessage, ...]
    decisions: tuple[str, ...] = ()


class WorktreeSnapshot(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    workspace: str
    git_root: str | None
    branch: str | None
    head: str | None
    dirty: bool
    changed_files: tuple[str, ...]
    diff_hash: str | None


class VerificationSnapshot(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    commands: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


class RedactionReport(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    replacements: tuple[str, ...] = ()


class SourceSession(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    id: str | None
    title: str | None = None


class HandoffBundle(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    schema_version: int
    bundle_id: str
    created_at: str
    source_agent: AgentKind
    target_agent: AgentKind
    workspace: str
    source_session: SourceSession
    conversation_digest: ConversationDigest
    worktree_snapshot: WorktreeSnapshot
    verification: VerificationSnapshot
    open_questions: tuple[str, ...] = ()
    next_actions: tuple[str, ...] = ()
    resume_prompt: str
    redaction_report: RedactionReport
