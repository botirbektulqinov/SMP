"""Test schemas."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field, model_validator

from app.core.time import ensure_utc
from app.models.test import Test
from app.services.schedule import is_group_window_active


class QuestionCreate(BaseModel):
    """Teacher-authored MCQ definition."""

    question: str = Field(min_length=1, max_length=1000)
    options: list[str] = Field(min_length=2, max_length=8)
    answer: int = Field(ge=0)
    topic: str = Field(default="General", min_length=1, max_length=120)
    explanation: str | None = Field(default=None, max_length=1000)
    image_data: str | None = None

    @model_validator(mode="after")
    def validate_answer_index(self) -> "QuestionCreate":
        """Ensure the answer points to a valid option index."""
        if self.answer >= len(self.options):
            raise ValueError("Answer index must match one of the provided options.")
        return self


class PublicQuestionRead(BaseModel):
    """Student-facing question without an answer key."""

    question: str
    options: list[str]
    topic: str
    explanation: str | None = None
    image_data: str | None = None


class PublicGroupOptionRead(BaseModel):
    """Student-selectable group option."""

    id: int
    name: str


class TestBase(BaseModel):
    """Shared test payload."""

    title: str = Field(min_length=3, max_length=255)
    questions_json: list[QuestionCreate] = Field(min_length=1, max_length=100)
    duration_minutes: int = Field(ge=1, le=240)
    active_from: datetime
    active_until: datetime
    group_id: int | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "TestBase":
        """Ensure the active window is valid."""
        if self.active_from.tzinfo is None or self.active_until.tzinfo is None:
            raise ValueError("active_from and active_until must include timezone information.")
        if self.active_from >= self.active_until:
            raise ValueError("active_until must be after active_from.")
        return self


class TestCreate(TestBase):
    """Create test payload."""


class TestUpdate(BaseModel):
    """Partial test update payload."""

    title: str | None = Field(default=None, min_length=3, max_length=255)
    questions_json: list[QuestionCreate] | None = Field(default=None, min_length=1, max_length=100)
    duration_minutes: int | None = Field(default=None, ge=1, le=240)
    active_from: datetime | None = None
    active_until: datetime | None = None
    group_id: int | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "TestUpdate":
        """Validate active window if both dates are supplied."""
        if self.active_from and self.active_until:
            if self.active_from.tzinfo is None or self.active_until.tzinfo is None:
                raise ValueError("active_from and active_until must include timezone information.")
            if self.active_from >= self.active_until:
                raise ValueError("active_until must be after active_from.")
        return self


class TestRead(BaseModel):
    """Teacher-facing test payload."""

    id: int
    title: str
    questions_json: list[QuestionCreate]
    duration_minutes: int
    active_from: datetime
    active_until: datetime
    link_uuid: str
    creator_id: int
    creator_name: str | None = None
    group_id: int | None = None
    group_name: str | None = None
    result_count: int = 0
    question_count: int = 0
    is_active: bool = False

    @classmethod
    def from_model(cls, exam: Test) -> "TestRead":
        """Serialize a test model with useful dashboard metadata."""
        now = datetime.now(UTC)
        window_active = ensure_utc(exam.active_from) <= now <= ensure_utc(exam.active_until)
        schedule_active = not getattr(exam, "group", None) or is_group_window_active(exam.group)
        return cls(
            id=exam.id,
            title=exam.title,
            questions_json=[QuestionCreate.model_validate(question) for question in exam.questions_json],
            duration_minutes=exam.duration_minutes,
            active_from=ensure_utc(exam.active_from),
            active_until=ensure_utc(exam.active_until),
            link_uuid=exam.link_uuid,
            creator_id=exam.creator_id,
            creator_name=exam.creator.name if getattr(exam, "creator", None) else None,
            group_id=exam.group_id,
            group_name=exam.group.name if getattr(exam, "group", None) else None,
            result_count=len(exam.results),
            question_count=len(exam.questions_json),
            is_active=window_active and schedule_active,
        )


class PublicTestRead(BaseModel):
    """Student-facing active test payload."""

    id: int
    title: str
    questions_json: list[PublicQuestionRead]
    duration_minutes: int
    active_until: datetime
    max_allowed_violations: int
    group_name: str | None = None
    group_weekday: int | None = None
    group_timezone: str | None = None
    available_groups: list[PublicGroupOptionRead] = []

    @classmethod
    def from_model(
        cls,
        exam: Test,
        *,
        max_allowed_violations: int,
        available_groups: list[PublicGroupOptionRead],
    ) -> "PublicTestRead":
        """Serialize a test without answer keys."""
        return cls(
            id=exam.id,
            title=exam.title,
            questions_json=[
                PublicQuestionRead(
                    question=question["question"],
                    options=question["options"],
                    topic=question.get("topic", "General"),
                    explanation=question.get("explanation"),
                    image_data=question.get("image_data"),
                )
                for question in exam.questions_json
            ],
            duration_minutes=exam.duration_minutes,
            active_until=ensure_utc(exam.active_until),
            max_allowed_violations=max_allowed_violations,
            group_name=exam.group.name if getattr(exam, "group", None) else None,
            group_weekday=exam.group.class_weekday if getattr(exam, "group", None) else None,
            group_timezone=exam.group.timezone if getattr(exam, "group", None) else None,
            available_groups=available_groups,
        )


class ImportedTestPreview(BaseModel):
    """Preview generated from a document import."""

    title: str
    questions_json: list[QuestionCreate]
    detected_question_count: int
