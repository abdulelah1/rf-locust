from collections import deque
from threading import Lock


class TestDataProvider:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._data = deque()
            cls._instance._lock = Lock()

        return cls._instance

    def get_next(self, test_data):
        with self._lock:
            if not test_data:
                raise IndexError("No test data available")
            test_data.rotate(-1)
            return test_data[0]
