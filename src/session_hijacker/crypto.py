import os
from pathlib import Path
from typing import Final

from cryptography.fernet import Fernet

KEY_FILE: Final = "key"


def load_or_create_key(config_dir: Path) -> bytes:
    config_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    key_path = config_dir / KEY_FILE
    if key_path.exists():
        return key_path.read_bytes()
    key = Fernet.generate_key()
    try:
        fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return key_path.read_bytes()
    with os.fdopen(fd, "wb") as handle:
        _ = handle.write(key)
    key_path.chmod(0o600)
    return key


def encrypt_text(config_dir: Path, plaintext: str) -> bytes:
    return Fernet(load_or_create_key(config_dir)).encrypt(plaintext.encode("utf-8"))


def decrypt_text(config_dir: Path, token: bytes) -> str:
    return Fernet(load_or_create_key(config_dir)).decrypt(token).decode("utf-8")
