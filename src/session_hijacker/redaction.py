import re
from typing import Final

from session_hijacker.models import RedactionReport

type RedactionPattern = tuple[str, re.Pattern[str]]

PATTERNS: Final[tuple[RedactionPattern, ...]] = (
    (
        "private_key",
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?"
            + r"-----END [A-Z0-9 ]*PRIVATE KEY-----",
            re.MULTILINE,
        ),
    ),
    (
        "authorization",
        re.compile(r"(?im)^\s*authorization\s*:\s*(?:bearer|basic)\s+\S+"),
    ),
    ("openai_api_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    (
        "env_secret",
        re.compile(r"(?im)^\s*[A-Z0-9_]*(?:TOKEN|KEY|SECRET|PASSWORD)\s*=\s*[^\s]+"),
    ),
)


def redact_text(text: str) -> tuple[str, RedactionReport]:
    redacted = text
    replacements: list[str] = []
    for label, pattern in PATTERNS:
        redacted, count = pattern.subn(f"[REDACTED:{label}]", redacted)
        if count > 0 and label not in replacements:
            replacements.append(label)
    return redacted, RedactionReport(replacements=tuple(replacements))
