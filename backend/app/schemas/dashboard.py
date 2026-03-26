"""Dashboard and analytics schemas."""

from datetime import datetime

from pydantic import BaseModel

from app.models.user import UserRole
from app.schemas.result import ResultRead


class OverviewMetricRead(BaseModel):
    """High-level dashboard metrics."""

    tests_count: int
    active_tests_count: int
    submissions_count: int
    average_score: float
    pass_rate: float


class TopicPerformanceRead(BaseModel):
    """Topic-level performance summary."""

    topic: str
    attempts: int
    correct: int
    success_rate: float


class StudentPerformanceRead(BaseModel):
    """Aggregated student-level view for teachers."""

    student_name: str
    exams_taken: int
    average_score: float
    latest_status: str
    strengths: list[str]
    weaknesses: list[str]
    group_id: int | None = None
    group_name: str | None = None


class TestPerformanceRead(BaseModel):
    """Aggregated exam-level view for teachers."""

    test_id: int
    title: str
    attempts: int
    average_score: float
    pass_rate: float


class GroupPerformanceRead(BaseModel):
    """Aggregated group-level insights."""

    group_id: int
    group_name: str
    attempts: int
    average_score: float
    pass_rate: float


class TeacherAnalyticsRead(BaseModel):
    """Teacher dashboard analytics bundle."""

    overview: OverviewMetricRead
    topic_performance: list[TopicPerformanceRead]
    student_performance: list[StudentPerformanceRead]
    test_performance: list[TestPerformanceRead]
    group_performance: list[GroupPerformanceRead]
    recent_results: list[ResultRead]


class GroupStudentRead(BaseModel):
    """Teacher view of students inside a specific group."""

    student_name: str
    group_id: int | None
    group_name: str | None
    attempts: int
    average_score: float
    pass_count: int
    fail_count: int
    cheat_count: int
    latest_submission: datetime | None


class StudentTopicInsightRead(BaseModel):
    """Topic performance inside a single student dashboard."""

    topic: str
    attempts: int
    correct: int
    success_rate: float


class StudentDashboardRead(BaseModel):
    """Detailed teacher dashboard for one student."""

    student_name: str
    group_id: int | None
    group_name: str | None
    attempts: int
    average_score: float
    pass_count: int
    fail_count: int
    cheat_count: int
    strengths: list[str]
    weaknesses: list[str]
    topic_performance: list[StudentTopicInsightRead]
    recent_results: list[ResultRead]


class AdminCountsRead(BaseModel):
    """Global counters for the admin dashboard."""

    users_count: int
    teachers_count: int
    admins_count: int
    groups_count: int
    tests_count: int
    submissions_count: int


class AdminUserRead(BaseModel):
    """Admin view of an authenticated user."""

    id: int
    name: str
    email: str
    role: UserRole
    tests_count: int
    submissions_count: int
    average_score: float


class AdminTeacherRead(BaseModel):
    """Focused teacher summary for admin operations."""

    teacher_id: int
    teacher_name: str
    email: str
    tests_count: int
    submissions_count: int
    average_score: float
    pass_rate: float


class AdminStudentRead(BaseModel):
    """Aggregated anonymous student view for admins."""

    student_name: str
    attempts: int
    average_score: float
    most_recent_submission: datetime | None


class AdminOverviewRead(BaseModel):
    """Admin dashboard bundle."""

    counts: AdminCountsRead
    users: list[AdminUserRead]
    teachers: list[AdminTeacherRead]
    students: list[AdminStudentRead]
    recent_results: list[ResultRead]
