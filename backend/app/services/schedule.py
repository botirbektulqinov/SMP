"""Schedule helpers for group-based access control."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def get_local_now(timezone_name: str) -> datetime:
    """Return current datetime converted to the given timezone."""
    try:
        timezone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        timezone = UTC
    return datetime.now(UTC).astimezone(timezone)


def is_group_window_active(group) -> bool:
    """Evaluate whether a group's recurring weekly schedule is active right now."""
    local_now = get_local_now(group.timezone)
    current_date = local_now.date()
    return (
        group.starts_on <= current_date <= group.ends_on
        and local_now.weekday() == group.class_weekday
    )
