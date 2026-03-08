from __future__ import annotations

from typing import Any, List, Tuple


class HashTable:
    """
    Simple hash table using separate chaining for collision handling.
    """

    def __init__(self, capacity: int = 101):
        if capacity < 5:
            capacity = 5
        self.capacity = capacity
        self.buckets: List[List[Tuple[Any, Any]]] = [[] for _ in range(self.capacity)]

    def _index(self, key: Any) -> int:
        return hash(key) % self.capacity

    def put(self, key: Any, value: Any) -> None:
        idx = self._index(key)
        bucket = self.buckets[idx]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))

    def get(self, key: Any, default: Any = None) -> Any:
        idx = self._index(key)
        bucket = self.buckets[idx]
        for k, v in bucket:
            if k == key:
                return v
        return default

    def contains(self, key: Any) -> bool:
        idx = self._index(key)
        bucket = self.buckets[idx]
        for k, _ in bucket:
            if k == key:
                return True
        return False
