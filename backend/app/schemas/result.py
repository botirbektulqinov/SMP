"""Result schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class SubmissionCreate(BaseModel):
    """Public submission payload."""

    student_name: str = Field(min_length=2, max_length=255)
    student_group_id: int | None = None
    answers: list[int | None]
    violations: int = Field(default=0, ge=0)


class SubmissionResponse(BaseModel):
    """Submission response."""

    id: int
    test_id: int
    student_name: str
    score: int
    violations: int
    answers_json: list[int | None]
    status: str
    submitted_at: datetime

    model_config = {"from_attributes": True}


class ResultTestSummary(BaseModel):
    """Compact test details for the result list."""

    id: int
    title: str


class ResultRead(SubmissionResponse):
    """Teacher-facing result payload."""

    test: ResultTestSummary | None = None
    student_group_id: int | None = None
    student_group_name: str | None = None

    @classmethod
    def from_model(cls, obj) -> "ResultRead":
        """Serialize a result row including test title metadata."""
        return cls(
            id=obj.id,
            test_id=obj.test_id,
            student_name=obj.student_name,
            score=obj.score,
            violations=obj.violations,
            answers_json=obj.answers_json,
            status=obj.status,
            submitted_at=obj.submitted_at,
            test=ResultTestSummary(id=obj.test.id, title=obj.test.title) if getattr(obj, "test", None) else None,
            student_group_id=obj.student_group_id,
            student_group_name=obj.student_group.name if getattr(obj, "student_group", None) else None,
        )
