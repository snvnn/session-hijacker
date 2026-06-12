from session_hijacker.redaction import redact_text


def test_redact_text_removes_known_secret_shapes() -> None:
    # Given: text containing common credential shapes.
    text = (
        "Authorization: Bearer ghp_1234567890abcdef1234567890abcdef1234\n"
        "OPENAI_API_KEY=sk-proj-abcdefghijklmnopqrstuvwxyz1234567890\n"
        "-----BEGIN OPENSSH PRIVATE KEY-----\n"
        "raw body\n"
        "-----END OPENSSH PRIVATE KEY-----"
    )

    # When: the text is redacted.
    redacted, report = redact_text(text)

    # Then: sensitive values are gone and replacement classes are reported.
    assert "ghp_1234567890abcdef" not in redacted
    assert "sk-proj-abcdefghijklmnopqrstuvwxyz" not in redacted
    assert "OPENSSH PRIVATE KEY" not in redacted
    assert "[REDACTED:authorization]" in redacted
    assert "authorization" in report.replacements
    assert "private_key" in report.replacements
