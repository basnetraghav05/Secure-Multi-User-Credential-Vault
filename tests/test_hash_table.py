import unittest

from app.datastructures.hash_table import HashTable


class _Key:
    def __init__(self, value: str):
        self.value = value

    def __hash__(self):
        return 1

    def __eq__(self, other):
        return isinstance(other, _Key) and self.value == other.value


class TestHashTable(unittest.TestCase):
    def test_put_get_contains(self):
        table = HashTable(capacity=7)
        table.put("a", 1)
        table.put("b", 2)
        self.assertTrue(table.contains("a"))
        self.assertEqual(table.get("a"), 1)
        self.assertFalse(table.contains("c"))
        self.assertIsNone(table.get("c"))

    def test_collision_handling(self):
        table = HashTable(capacity=3)
        k1 = _Key("x")
        k2 = _Key("y")
        table.put(k1, "first")
        table.put(k2, "second")
        self.assertEqual(table.get(k1), "first")
        self.assertEqual(table.get(k2), "second")


if __name__ == "__main__":
    unittest.main()
