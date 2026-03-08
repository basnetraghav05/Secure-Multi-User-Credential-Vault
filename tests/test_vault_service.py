import json
import os
import tempfile
import unittest
from pathlib import Path

from app.core.auth_service import AuthService
from app.core.crypto_service import CryptoService
from app.core.vault_service import VaultService
from app.storage.db import init_db


class TestVaultService(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "vault.db"
        self.key_path = Path(self.tmp_dir.name) / "secret.key"
        os.environ["VAULT_DB_PATH"] = str(self.db_path)
        os.environ["VAULT_KEY_PATH"] = str(self.key_path)

        init_db()
        self.auth = AuthService()
        ok, _msg = self.auth.register_user("alice", "Password123!", "user")
        self.assertTrue(ok)

        login_ok, _msg, user = self.auth.login_user("alice", "Password123!")
        self.assertTrue(login_ok)
        self.user = user

        self.vault = VaultService()

    def tearDown(self):
        os.environ.pop("VAULT_DB_PATH", None)
        os.environ.pop("VAULT_KEY_PATH", None)
        self.tmp_dir.cleanup()

    def test_add_get_update_delete(self):
        ok, msg = self.vault.add_credential(self.user, "example.com", "alice", "Secr3t!")
        self.assertTrue(ok, msg)

        creds = self.vault.get_credentials(self.user)
        self.assertEqual(len(creds), 1)
        self.assertEqual(creds[0]["site"], "example.com")

        cred_id = creds[0]["id"]
        ok, msg = self.vault.update_credential(self.user, cred_id, "example.org", "alice2", "NewPass!1")
        self.assertTrue(ok, msg)

        creds = self.vault.get_credentials(self.user)
        self.assertEqual(creds[0]["site"], "example.org")

        ok, msg = self.vault.delete_credential(self.user, cred_id)
        self.assertTrue(ok, msg)
        self.assertEqual(self.vault.get_credentials(self.user), [])

    def test_password_reuse_detection(self):
        ok, _msg = self.vault.add_credential(self.user, "one.com", "alice", "ReuseMe1!")
        self.assertTrue(ok)
        ok, msg = self.vault.add_credential(self.user, "two.com", "alice", "ReuseMe1!")
        self.assertFalse(ok)
        self.assertIn("reuse", msg.lower())

    def test_export_backup(self):
        self.vault.add_credential(self.user, "site.com", "alice", "VaultP@ss9")
        ok, msg, path = self.vault.export_backup(self.user)
        self.assertTrue(ok, msg)
        self.assertTrue(path.exists())

        crypto = CryptoService()
        payload = crypto.decrypt(path.read_text(encoding="utf-8"))
        data = json.loads(payload)
        self.assertEqual(data[0]["site"], "site.com")


if __name__ == "__main__":
    unittest.main()
