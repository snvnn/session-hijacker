from pathlib import Path
from typing import ClassVar

from pydantic import BaseModel, ConfigDict

from session_hijacker.models import (
    SCHEMA_VERSION,
    AgentKind,
    ConversationDigest,
    HandoffBundle,
    RedactionReport,
    SessionMessage,
    SourceSession,
    VerificationSnapshot,
    WorktreeSnapshot,
)
from session_hijacker.prompt import build_resume_prompt
from session_hijacker.redaction import redact_text
from session_hijacker.time_ids import new_bundle_id, utc_now_iso


class RawSessionMessage(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    role: str = "user"
    content: str
    timestamp: str | None = None


class CapturedSession(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    source_agent: AgentKind
    session_id: str | None
    title: str | None
    messages: tuple[RawSessionMessage, ...]


def build_bundle(
    *,
    captured: CapturedSession,
    target_agent: AgentKind,
    workspace: Path,
    worktree: WorktreeSnapshot,
) -> HandoffBundle:
    safe_messages, report = _redact_messages(captured.messages)
    digest = ConversationDigest(
        title=captured.title,
        summary=_summary(captured, safe_messages),
        recent_messages=safe_messages,
    )
    source_session = SourceSession(id=captured.session_id, title=captured.title)
    verification = VerificationSnapshot()
    next_actions = (
        "Inspect the current worktree and continue from the captured context.",
    )
    prompt = build_resume_prompt(
        source_agent=captured.source_agent,
        target_agent=target_agent,
        source_session=source_session,
        digest=digest,
        worktree=worktree,
        verification=verification,
        open_questions=(),
        next_actions=next_actions,
    )
    return HandoffBundle(
        schema_version=SCHEMA_VERSION,
        bundle_id=new_bundle_id(),
        created_at=utc_now_iso(),
        source_agent=captured.source_agent,
        target_agent=target_agent,
        workspace=str(workspace),
        source_session=source_session,
        conversation_digest=digest,
        worktree_snapshot=worktree,
        verification=verification,
        next_actions=next_actions,
        resume_prompt=prompt,
        redaction_report=report,
    )


def _redact_messages(
    messages: tuple[RawSessionMessage, ...],
) -> tuple[tuple[SessionMessage, ...], RedactionReport]:
    safe: list[SessionMessage] = []
    replacements: list[str] = []
    for message in messages[-12:]:
        content, report = redact_text(message.content)
        for replacement in report.replacements:
            if replacement not in replacements:
                replacements.append(replacement)
        safe.append(
            SessionMessage(
                role=message.role,
                content=content,
                timestamp=message.timestamp,
            )
        )
    return tuple(safe), RedactionReport(replacements=tuple(replacements))


def _summary(
    captured: CapturedSession,
    messages: tuple[SessionMessage, ...],
) -> str:
    title = captured.title or "untitled session"
    count = len(messages)
    return (
        f"Captured {count} recent message(s) from "
        f"{captured.source_agent.value}: {title}."
    )
