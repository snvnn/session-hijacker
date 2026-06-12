from pathlib import Path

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
from session_hijacker.storage import BundleStore


def _bundle(marker: str, workspace: Path) -> HandoffBundle:
    return HandoffBundle(
        schema_version=SCHEMA_VERSION,
        bundle_id="bundle-test",
        created_at="2026-06-12T00:00:00+00:00",
        source_agent=AgentKind.CODEX,
        target_agent=AgentKind.HERMES,
        workspace=str(workspace),
        source_session=SourceSession(id="session-1", title="Demo"),
        conversation_digest=ConversationDigest(
            title="Demo",
            summary="Captured test session",
            recent_messages=(SessionMessage(role="user", content=marker),),
        ),
        worktree_snapshot=WorktreeSnapshot(
            workspace=str(workspace),
            git_root=None,
            branch=None,
            head=None,
            dirty=False,
            changed_files=(),
            diff_hash=None,
        ),
        verification=VerificationSnapshot(),
        next_actions=("Continue the task.",),
        resume_prompt="Resume with care.",
        redaction_report=RedactionReport(replacements=("test",)),
    )


def test_bundle_store_encrypts_payload_on_disk(tmp_path: Path) -> None:
    # Given: a bundle store and a payload containing a marker string.
    marker = "plaintext-marker-never-store"
    workspace = tmp_path / "project"
    store = BundleStore(data_dir=tmp_path / "data", config_dir=tmp_path / "config")

    # When: the bundle is saved and loaded.
    bundle_id = store.save(_bundle(marker, workspace))
    loaded = store.load(bundle_id)

    # Then: loading preserves the bundle while disk payload files stay encrypted.
    assert loaded.bundle_id == "bundle-test"
    assert loaded.conversation_digest.recent_messages[0].content == marker
    disk_text = "\n".join(
        path.read_text("utf-8")
        for path in (tmp_path / "data").rglob("*")
        if path.is_file()
    )
    assert marker not in disk_text
    assert "bundle-test" in disk_text
