
from typing import Any, Optional

class LRUCache:


    def __init__(self, item_limit: int):
        if item_limit <= 0:
            raise ValueError("item_limit must be > 0")
        self.item_limit = item_limit
        # store mapping of key -> value
        self._data: dict[str, Any] = {}
        # simple recency using list of keys, most recently used at end
        self._recency: list[str] = []

    def has(self, key: str) -> bool:
        if key not in self._data:
            return False
        # mark as recently used
        try:
            self._recency.remove(key)
        except ValueError:
            pass
        self._recency.append(key)
        return True

    def get(self, key: str) -> Optional[Any]:
        if key not in self._data:
            return None
        # mark recent
        try:
            self._recency.remove(key)
        except ValueError:
            pass
        self._recency.append(key)
        return self._data[key]

    def set(self, key: str, value: Any):
        # if key exists, update and mark recent
        if key in self._data:
            self._data[key] = value
            try:
                self._recency.remove(key)
            except ValueError:
                pass
            self._recency.append(key)
            return

        # new key: if we're at capacity, evict least recently used
        if len(self._data) >= self.item_limit:
            # least recently used is at start of _recency
            if self._recency:
                lru_key = self._recency.pop(0)
                # remove from data if exists
                if lru_key in self._data:
                    del self._data[lru_key]

        # insert new key as most recent
        self._data[key] = value
        # ensure it's at the end of recency
        try:
            self._recency.remove(key)
        except ValueError:
            pass
        self._recency.append(key)
