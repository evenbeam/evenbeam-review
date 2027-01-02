"""Webhook events that came already."""

import hashlib
import threading
from collections import OrderedDict
from typing import ClassVar


class Deliveries:
    """Known by the hash of the body: the signature covers the body, but not
    the delivery id in the header, which anyone can change."""

    KEEP: ClassVar[int] = 10_000

    def __init__(self) -> None:
        self._seen: OrderedDict[str, None] = OrderedDict()
        self._lock = threading.Lock()

    def is_new(self, body: bytes) -> bool:
        """True one time for each body."""
        key = hashlib.sha256(body).hexdigest()
        with self._lock:
            if key in self._seen:
                return False
            self._seen[key] = None
            if len(self._seen) > self.KEEP:
                self._seen.popitem(last=False)
            return True
