import os
from pathlib import Path


def default_data_dir() -> Path:
    return Path(
        os.environ.get(
            "SESSION_HIJACKER_DATA_DIR",
            str(Path.home() / ".local" / "share" / "session-hijacker"),
        )
    )


def default_config_dir() -> Path:
    return Path(
        os.environ.get(
            "SESSION_HIJACKER_CONFIG_DIR",
            str(Path.home() / ".config" / "session-hijacker"),
        )
    )


def default_codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))


def default_hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes")))
