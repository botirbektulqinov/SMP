"""Group schemas."""

from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.services.schedule import is_group_window_active

WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class GroupBase(BaseModel):
    """Shared group payload."""

    name: str = Field(min_length=2, max_length=255)
    class_weekday: int = Field(ge=0, le=6)
    starts_on: date
    ends_on: date
    timezone: str = Field(default="Asia/Karachi", min_length=2, max_length=64)

    @model_validator(mode="after")
    def validate_dates(self) -> "GroupBase":
        """Ensure schedule date window is valid."""
        if self.starts_on > self.ends_on:
            raise ValueError("ends_on must be greater than or equal to starts_on.")
        return self


class GroupCreate(GroupBase):
    """Create group payload."""


class GroupUpdate(BaseModel):
    """Update group payload."""

    name: str | None = Field(default=None, min_length=2, max_length=255)
    class_weekday: int | None = Field(default=None, ge=0, le=6)
    starts_on: date | None = None
    ends_on: date | None = None
    timezone: str | None = Field(default=None, min_length=2, max_length=64)

    @model_validator(mode="after")
    def validate_dates(self) -> "GroupUpdate":
        """Ensure updated window remains valid when both dates are supplied."""
        if self.starts_on and self.ends_on and self.starts_on > self.ends_on:
            raise ValueError("ends_on must be greater than or equal to starts_on.")
        return self


class GroupRead(BaseModel):
    """Teacher-facing group payload."""

    id: int
    name: str
    class_weekday: int
    weekday_name: str
    starts_on: date
    ends_on: date
    timezone: str
    creator_id: int
    tests_count: int = 0
    is_active_today: bool = False

    @classmethod
    def from_model(cls, group) -> "GroupRead":
        """Serialize a group row with activity metadata."""
        return cls(
            id=group.id,
            name=group.name,
            class_weekday=group.class_weekday,
            weekday_name=WEEKDAY_NAMES[group.class_weekday],
            starts_on=group.starts_on,
            ends_on=group.ends_on,
            timezone=group.timezone,
            creator_id=group.creator_id,
            tests_count=len(getattr(group, "tests", []) or []),
            is_active_today=is_group_window_active(group),
        )
