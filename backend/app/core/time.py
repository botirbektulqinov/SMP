"""Datetime helpers."""

from datetime import UTC, datetime


def ensure_utc(value: datetime) -> datetime:
    """Coerce naive datetimes to UTC for sqlite-backed development and tests."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
