"""Coding challenge schemas."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field, model_validator

from app.core.time import ensure_utc
from app.services.schedule import is_group_window_active


class CodingTestCaseBase(BaseModel):
    """Teacher-authored coding test case."""

    input: str = Field(min_length=1)
    expected_output: str = Field(min_length=1)
    is_hidden: bool = False


class CodingChallengeBase(BaseModel):
    """Shared coding challenge payload."""

    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10)
    function_name: str = Field(min_length=1, max_length=120)
    starter_code: str = Field(default="")
    duration_minutes: int = Field(ge=1, le=240)
    active_from: datetime
    active_until: datetime
    group_id: int | None = None
    test_cases_json: list[CodingTestCaseBase] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_dates(self) -> "CodingChallengeBase":
        if self.active_from.tzinfo is None or self.active_until.tzinfo is None:
            raise ValueError("active_from and active_until must include timezone information.")
        if self.active_from >= self.active_until:
            raise ValueError("active_until must be after active_from.")
        return self


class CodingChallengeCreate(CodingChallengeBase):
    """Create challenge payload."""


class CodingChallengeUpdate(BaseModel):
    """Partial update payload."""

    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=10)
    function_name: str | None = Field(default=None, min_length=1, max_length=120)
    starter_code: str | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=240)
    active_from: datetime | None = None
    active_until: datetime | None = None
    group_id: int | None = None
    test_cases_json: list[CodingTestCaseBase] | None = Field(default=None, min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_dates(self) -> "CodingChallengeUpdate":
        if self.active_from and self.active_until:
            if self.active_from.tzinfo is None or self.active_until.tzinfo is None:
                raise ValueError("active_from and active_until must include timezone information.")
            if self.active_from >= self.active_until:
                raise ValueError("active_until must be after active_from.")
        return self


class CodingChallengeRead(BaseModel):
    """Teacher-facing challenge payload."""

    id: int
    title: str
    description: str
    function_name: str
    starter_code: str
    language: str
    duration_minutes: int
    active_from: datetime
    active_until: datetime
    link_uuid: str
    creator_id: int
    group_id: int | None = None
    group_name: str | None = None
    submissions_count: int = 0
    is_active: bool = False
    test_cases_json: list[CodingTestCaseBase]

    @classmethod
    def from_model(cls, challenge) -> "CodingChallengeRead":
        now = datetime.now(UTC)
        window_active = ensure_utc(challenge.active_from) <= now <= ensure_utc(challenge.active_until)
        schedule_active = not getattr(challenge, "group", None) or is_group_window_active(challenge.group)
        return cls(
            id=challenge.id,
            title=challenge.title,
            description=challenge.description,
            function_name=challenge.function_name,
            starter_code=challenge.starter_code,
            language=challenge.language,
            duration_minutes=challenge.duration_minutes,
            active_from=ensure_utc(challenge.active_from),
            active_until=ensure_utc(challenge.active_until),
            link_uuid=challenge.link_uuid,
            creator_id=challenge.creator_id,
            group_id=challenge.group_id,
            group_name=challenge.group.name if getattr(challenge, "group", None) else None,
            submissions_count=len(getattr(challenge, "submissions", []) or []),
            is_active=window_active and schedule_active,
            test_cases_json=[CodingTestCaseBase.model_validate(case) for case in challenge.test_cases_json],
        )


class PublicGroupOptionRead(BaseModel):
    """Student-selectable group option."""

    id: int
    name: str


class PublicCodingTestCaseRead(BaseModel):
    """Student-facing coding test case."""

    input: str
    expected_output: str


class PublicCodingChallengeRead(BaseModel):
    """Student-facing coding challenge payload."""

    id: int
    title: str
    description: str
    function_name: str
    starter_code: str
    language: str
    duration_minutes: int
    active_until: datetime
    max_allowed_violations: int
    group_name: str | None = None
    available_groups: list[PublicGroupOptionRead] = []
    visible_test_cases: list[PublicCodingTestCaseRead]

    @classmethod
    def from_model(
        cls,
        challenge,
        *,
        available_groups: list[PublicGroupOptionRead],
        max_allowed_violations: int,
    ) -> "PublicCodingChallengeRead":
        return cls(
            id=challenge.id,
            title=challenge.title,
            description=challenge.description,
            function_name=challenge.function_name,
            starter_code=challenge.starter_code,
            language=challenge.language,
            duration_minutes=challenge.duration_minutes,
            active_until=ensure_utc(challenge.active_until),
            max_allowed_violations=max_allowed_violations,
            group_name=challenge.group.name if getattr(challenge, "group", None) else None,
            available_groups=available_groups,
            visible_test_cases=[
                PublicCodingTestCaseRead(input=case["input"], expected_output=case["expected_output"])
                for case in challenge.test_cases_json
                if not case.get("is_hidden", False)
            ],
        )


class CodingSubmissionCreate(BaseModel):
    """Student coding submission payload."""

    student_name: str = Field(min_length=2, max_length=255)
    student_group_id: int | None = None
    code: str = Field(min_length=1)
    violations: int = Field(default=0, ge=0)


class CodingCaseResultRead(BaseModel):
    """Single case evaluation result."""

    input: str
    expected_output: str
    actual_output: str | None
    passed: bool
    error: str | None = None
    is_hidden: bool = False


class CodingExecutionRead(BaseModel):
    """Transient execution result for a run/preview action."""

    passed_count: int
    total_count: int
    status: str
    results_json: list[CodingCaseResultRead]


class CodingSubmissionRead(BaseModel):
    """Persisted coding submission."""

    id: int
    challenge_id: int
    student_name: str
    student_group_id: int | None = None
    student_group_name: str | None = None
    passed_count: int
    total_count: int
    violations: int
    status: str
    results_json: list[CodingCaseResultRead]
    submitted_at: datetime

    @classmethod
    def from_model(cls, submission) -> "CodingSubmissionRead":
        fallback_group = (
            submission.challenge.group
            if getattr(submission, "challenge", None) and getattr(submission.challenge, "group", None)
            else None
        )
        return cls(
            id=submission.id,
            challenge_id=submission.challenge_id,
            student_name=submission.student_name,
            student_group_id=submission.student_group_id or (fallback_group.id if fallback_group else None),
            student_group_name=(
                submission.student_group.name
                if getattr(submission, "student_group", None)
                else fallback_group.name if fallback_group else None
            ),
            passed_count=submission.passed_count,
            total_count=submission.total_count,
            violations=submission.violations,
            status=submission.status,
            results_json=[CodingCaseResultRead.model_validate(item) for item in submission.results_json],
            submitted_at=submission.submitted_at,
        )


class CodingStudentSummaryRead(BaseModel):
    """Teacher-facing coding summary per student inside one challenge."""

    student_name: str
    student_group_id: int | None = None
    student_group_name: str | None = None
    attempts: int
    average_pass_rate: float
    best_pass_rate: float
    pass_count: int
    fail_count: int
    cheat_count: int
    total_violations: int
    latest_status: str
    latest_submission: datetime | None = None


class CodingCasePerformanceRead(BaseModel):
    """Per-case performance across a student's submissions."""

    label: str
    input: str
    expected_output: str
    is_hidden: bool
    attempts: int
    pass_count: int
    pass_rate: float


class CodingStudentDashboardRead(BaseModel):
    """Teacher-facing dashboard for one student's coding history in one challenge."""

    challenge_id: int
    challenge_title: str
    student_name: str
    student_group_id: int | None = None
    student_group_name: str | None = None
    attempts: int
    average_pass_rate: float
    best_pass_rate: float
    pass_count: int
    fail_count: int
    cheat_count: int
    total_violations: int
    latest_status: str
    latest_submission: datetime | None = None
    case_performance: list[CodingCasePerformanceRead]
    recent_submissions: list[CodingSubmissionRead]
