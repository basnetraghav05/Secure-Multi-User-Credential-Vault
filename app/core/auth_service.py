from __future__ import annotations

import bcrypt
from datetime import datetime
from typing import Optional, Tuple, Dict

from app.storage.db import get_connection


class AuthService:
    """Handles registration, login, and audit logging."""

    def register_user(self, username: str, password: str, role: str) -> Tuple[bool, str]:
        username = username.strip()

        # Basic validation (secure programming principle)
        if not username or not password:
            return False, "Username and password are required."
        if len(username) < 3:
            return False, "Username must be at least 3 characters."
        if len(password) < 8:
            return False, "Password must be at least 8 characters."
        if role not in ("admin", "user"):
            return False, "Invalid role selected."

        # Hash password (one-way)
        pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        created_at = datetime.utcnow().isoformat()

        try:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute(
                "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
                (username, pw_hash, role, created_at),
            )
            conn.commit()

            # Log action (user_id unknown until fetch)
            cur.execute("SELECT id FROM users WHERE username = ?", (username,))
            user_id = cur.fetchone()[0]
            self._log(conn, user_id, "REGISTER", f"New user registered with role={role}")

            conn.commit()
            conn.close()
            return True, "Registration successful."
        except Exception as e:
            return False, f"Registration failed: {e}"

    def login_user(self, username: str, password: str) -> Tuple[bool, str, Optional[Dict]]:
        username = username.strip()

        if not username or not password:
            return False, "Username and password are required.", None

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, username, password_hash, role FROM users WHERE username = ?", (username,))
        row = cur.fetchone()

        if not row:
            conn.close()
            return False, "User not found.", None

        user_id, uname, pw_hash, role = row

        if bcrypt.checkpw(password.encode("utf-8"), pw_hash.encode("utf-8")):
            self._log(conn, user_id, "LOGIN_SUCCESS", "User logged in successfully")
            conn.commit()
            conn.close()
            return True, "Login successful.", {"id": user_id, "username": uname, "role": role}

        self._log(conn, user_id, "LOGIN_FAILED", "Wrong password attempt")
        conn.commit()
        conn.close()
        return False, "Invalid password.", None

    def list_users(self) -> Tuple[bool, str, list]:
        """
        Return all users with id, username, and role.
        """
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("SELECT id, username, role FROM users ORDER BY username")
            rows = cur.fetchall()
            conn.close()
            return True, "OK", rows
        except Exception as e:
            return False, f"Failed to load users: {e}", []

    def _log(self, conn, user_id: Optional[int], action: str, details: str) -> None:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_logs (user_id, action, details, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, action, details, datetime.utcnow().isoformat()),
        )
