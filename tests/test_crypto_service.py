import os
import tempfile
import unittest
from pathlib import Path

from app.core.crypto_service import CryptoService


class TestCryptoService(unittest.TestCase):
    def test_persisted_key_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            key_path = Path(tmp) / "secret.key"
            os.environ["VAULT_KEY_PATH"] = str(key_path)

            service_a = CryptoService()
            token = service_a.encrypt("top-secret")
            self.assertTrue(key_path.exists())

            service_b = CryptoService()
            plaintext = service_b.decrypt(token)
            self.assertEqual(plaintext, "top-secret")

        os.environ.pop("VAULT_KEY_PATH", None)


if __name__ == "__main__":
    unittest.main()
