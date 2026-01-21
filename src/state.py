from src.shared_state import SharedStateManager


class SharedStateWrapper(SharedStateManager):
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_artifacts(self):
        return self.get("artifacts", [])

    def get_events(self, limit: int = 100):
        events = self.get("events", [])
        return events[-limit:] if limit else events


SharedState = SharedStateWrapper
