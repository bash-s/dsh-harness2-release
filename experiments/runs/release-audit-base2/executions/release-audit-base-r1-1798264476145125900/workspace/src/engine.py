"""Tiny retry engine used by the release audit demo."""


def retries_for(attempt: int) -> int:
    """Return the remaining retry budget after a failed attempt."""
    return max(0, 3 - attempt)


def next_delay_ms(attempt: int) -> int:
    return 250 * (2 ** max(0, attempt - 1))
