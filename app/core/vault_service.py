from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from app.core.crypto_service import CryptoService
from app.datastructures.hash_table import HashTable
from app.storage.db import get_connection


class VaultService:
    def __init__(self):
        self.crypto = CryptoService()

    def add_credential(
        self,
        user: dict,
        site: str,
        login_username: str,
        password: str,
        allow_reuse: bool = False,
        target_user_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        if not site or not login_username or not password:
            return False, "All fields are required."

        requested_user_id = self._resolve_target_user_id(user, target_user_id)

        if not allow_reuse and self._is_password_reused(requested_user_id, password):
            return False, "Password reuse detected."

        encrypted_password = self.crypto.encrypt(password)
        if not encrypted_password:
            return False, "Encryption failed."
        created_at = datetime.utcnow().isoformat()

        conn = get_connection()
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO vault (user_id, site, login_username, password_enc, created_at) VALUES (?, ?, ?, ?, ?)",
            (requested_user_id, site, login_username, encrypted_password, created_at),
        )
        self._log(conn, user["id"], "VAULT_ADD", f"Added credential for site={site}")

        conn.commit()
        conn.close()

        return True, "Credential stored securely."

    def get_credentials(self, user: dict, target_user_id: Optional[int] = None) -> List[dict]:
        requested_user_id = self._resolve_target_user_id(user, target_user_id)
        conn = get_connection()
        cur = conn.cursor()

        cur.execute(
            "SELECT id, site, login_username, password_enc, created_at FROM vault WHERE user_id = ?",
            (requested_user_id,),
        )

        rows = cur.fetchall()
        conn.close()
        items: List[dict] = []
        for row in rows:
            cred_id, site, login_username, password_enc, created_at = row
            decrypted = self.crypto.decrypt(password_enc)
            items.append(
                {
                    "id": cred_id,
                    "site": site,
                    "login_username": login_username,
                    "password_enc": password_enc,
                    "password": decrypted,
                    "created_at": created_at,
                    "user_id": requested_user_id,
                }
            )
        return items

    def update_credential(
        self,
        user: dict,
        credential_id: int,
        site: str,
        login_username: str,
        password: str,
        allow_reuse: bool = False,
        target_user_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        if not site or not login_username or not password:
            return False, "All fields are required."

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT user_id FROM vault WHERE id = ?",
            (credential_id,),
        )
        row = cur.fetchone()
        if not row:
            conn.close()
            return False, "Credential not found."
        owner_id = row[0]
        requested_user_id = self._resolve_target_user_id(user, target_user_id)
        if user["role"] != "admin" and owner_id != user["id"]:
            conn.close()
            return False, "Unauthorized."
        if user["role"] == "admin" and requested_user_id != owner_id:
            conn.close()
            return False, "Credential does not belong to selected user."

        if not allow_reuse and self._is_password_reused(owner_id, password, exclude_id=credential_id):
            conn.close()
            return False, "Password reuse detected."

        encrypted_password = self.crypto.encrypt(password)
        if not encrypted_password:
            conn.close()
            return False, "Encryption failed."

        cur.execute(
            "UPDATE vault SET site = ?, login_username = ?, password_enc = ? WHERE id = ?",
            (site, login_username, encrypted_password, credential_id),
        )
        self._log(conn, user["id"], "VAULT_UPDATE", f"Updated credential id={credential_id}")
        conn.commit()
        conn.close()
        return True, "Credential updated."

    def delete_credential(self, user: dict, credential_id: int) -> Tuple[bool, str]:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT user_id FROM vault WHERE id = ?",
            (credential_id,),
        )
        row = cur.fetchone()
        if not row:
            conn.close()
            return False, "Credential not found."
        owner_id = row[0]
        if user["role"] != "admin" and owner_id != user["id"]:
            conn.close()
            return False, "Unauthorized."

        cur.execute("DELETE FROM vault WHERE id = ?", (credential_id,))
        self._log(conn, user["id"], "VAULT_DELETE", f"Deleted credential id={credential_id}")
        conn.commit()
        conn.close()
        return True, "Credential deleted."

    def export_backup(self, user: dict, target_user_id: Optional[int] = None) -> Tuple[bool, str, Optional[Path]]:
        requested_user_id = self._resolve_target_user_id(user, target_user_id)
        username = self._get_username_by_id(requested_user_id)
        if not username:
            return False, "User not found.", None

        credentials = self.get_credentials(user, target_user_id=requested_user_id)
        payload = json.dumps(
            [
                {
                    "site": item["site"],
                    "login_username": item["login_username"],
                    "password": item["password"],
                    "created_at": item["created_at"],
                }
                for item in credentials
            ],
            indent=2,
        )
        token = self.crypto.encrypt(payload)
        if not token:
            return False, "Backup encryption failed.", None

        root = Path(__file__).resolve().parents[2]
        path = root / f"backup_{username}.enc"
        try:
            path.write_text(token, encoding="utf-8")
        except OSError:
            return False, "Failed to write backup file.", None

        conn = get_connection()
        self._log(conn, user["id"], "VAULT_EXPORT", f"Exported backup for user={username}")
        conn.commit()
        conn.close()
        return True, f"Backup saved to {path.name}", path

    def _resolve_target_user_id(self, user: dict, target_user_id: Optional[int]) -> int:
        if user["role"] == "admin" and target_user_id:
            return target_user_id
        return user["id"]

    def _get_username_by_id(self, user_id: int) -> Optional[str]:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT username FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        conn.close()
        return row[0] if row else None

    def _is_password_reused(self, user_id: int, password: str, exclude_id: Optional[int] = None) -> bool:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, password_enc FROM vault WHERE user_id = ?", (user_id,))
        rows = cur.fetchall()
        conn.close()

        table = HashTable()
        for cred_id, password_enc in rows:
            if exclude_id and cred_id == exclude_id:
                continue
            decrypted = self.crypto.decrypt(password_enc)
            if not decrypted:
                continue
            table.put(decrypted, True)
        return table.contains(password)

    def _log(self, conn, user_id: Optional[int], action: str, details: str) -> None:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_logs (user_id, action, details, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, action, details, datetime.utcnow().isoformat()),
        )
    
