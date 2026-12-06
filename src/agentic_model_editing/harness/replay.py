"""Replay recorded wall-clock boundaries and transport failure; next read cli.py."""


class RecordedClock:
    """Supply recorded call boundaries to deterministic fake-model replay."""
    def __init__(self, values):
        self.values, self.last = iter(values), 0.

    def __call__(self):
        self.last = next(self.values,self.last)
        return self.last


class FailedClient:
    """Replay successful replies, then reproduce a recorded transport failure."""
    def __init__(self, client):
        self.client = client

    def chat(self, messages, schemas, max_tokens):
        """Return a normalized reply for the supplied messages and typed tools."""
        from .clients import Reply
        value = next(self.client.replies,None)
        if value is None:
            raise RuntimeError('recorded provider failure')
        return Reply(**value)
