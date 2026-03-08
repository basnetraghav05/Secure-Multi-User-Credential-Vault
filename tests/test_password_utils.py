import unittest

from app.core.password_utils import score_password


class TestPasswordUtils(unittest.TestCase):
    def test_score_empty(self):
        self.assertEqual(score_password(""), 0)

    def test_score_weak(self):
        self.assertEqual(score_password("short"), 0)

    def test_score_medium(self):
        self.assertGreaterEqual(score_password("Password1"), 3)

    def test_score_strong(self):
        self.assertEqual(score_password("Str0ng!Passw0rd"), 5)


if __name__ == "__main__":
    unittest.main()
