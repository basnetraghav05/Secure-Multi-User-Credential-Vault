from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken


class CryptoService:
    """
    Handles encryption and decryption of vault passwords with a persisted Fernet key.
    """

    def __init__(self, key_path: Optional[Path] = None):
        """
        Initialize the service and load (or create) the Fernet key.

        Args:
            key_path: Optional path to the key file. Defaults to `secret.key`
                in the project root.
        """
        env_path = os.getenv("VAULT_KEY_PATH")
        default_path = Path(__file__).resolve().parents[2] / "secret.key"
        self.key_path = key_path or (Path(env_path) if env_path else default_path)
        self.key = self._load_or_create_key()
        self.cipher = Fernet(self.key)

    def _load_or_create_key(self) -> bytes:
        """
        Load the Fernet key from disk if present; otherwise create and persist it.

        Returns:
            The Fernet key bytes.
        """
        try:
            if self.key_path.exists():
                return self.key_path.read_bytes()
        except OSError:
            # Fall back to generating a new key if we cannot read the file.
            pass

        key = Fernet.generate_key()
        try:
            self.key_path.write_bytes(key)
        except OSError:
            # If we cannot write the file, keep the key in memory only.
            pass
        return key

    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a plaintext string and return a URL-safe token.

        Args:
            plaintext: The text to encrypt.

        Returns:
            The encrypted token as a UTF-8 string.
        """
        try:
            encrypted = self.cipher.encrypt(plaintext.encode("utf-8"))
        except (TypeError, ValueError):
            return ""
        return encrypted.decode("utf-8")

    def decrypt(self, token: str) -> str:
        """
        Decrypt a token and return the plaintext string.

        Args:
            token: The encrypted token string.

        Returns:
            The decrypted plaintext, or an empty string on failure.
        """
        try:
            decrypted = self.cipher.decrypt(token.encode("utf-8"))
        except (InvalidToken, TypeError, ValueError):
            return ""
        return decrypted.decode("utf-8")
