import json
from pathlib import Path

from session_hijacker.file_io import atomic_write_text
from session_hijacker.models import BundleId, HandoffBundle
from session_hijacker.time_ids import utc_now_iso


def import_bundle_to_hermes(bundle: HandoffBundle, hermes_home: Path) -> str:
    session_id = f"handoff_{bundle.bundle_id}"
    session_dir = hermes_home / "sessions"
    session_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "session_id": session_id,
        "platform": "session-hijacker",
        "model": "handoff",
        "session_start": utc_now_iso(),
        "last_updated": utc_now_iso(),
        "message_count": 1,
        "messages": [
            {
                "role": "user",
                "content": bundle.resume_prompt,
                "timestamp": utc_now_iso(),
            }
        ],
        "source_bundle_id": BundleId(bundle.bundle_id),
    }
    atomic_write_text(
        session_dir / f"session_{session_id}.json",
        json.dumps(payload, ensure_ascii=False, indent=2),
    )
    return session_id
