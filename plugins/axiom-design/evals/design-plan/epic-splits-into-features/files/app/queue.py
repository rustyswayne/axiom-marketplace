"""The integration queue client. Every export goes through it (ADR-001)."""


def send(topic, rows):
    """Send ``rows`` to ``topic``; raises QueueError after three retries."""
    raise NotImplementedError
