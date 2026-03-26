"""Analytics services for teacher and admin dashboards."""

from collections import defaultdict
from datetime import UTC, datetime

from app.core.time import ensure_utc
from app.models.user import User, UserRole
from app.schemas.dashboard import (
    AdminCountsRead,
    AdminOverviewRead,
    AdminStudentRead,
    AdminTeacherRead,
    GroupStudentRead,
    GroupPerformanceRead,
    AdminUserRead,
    OverviewMetricRead,
    StudentDashboardRead,
    StudentPerformanceRead,
    StudentTopicInsightRead,
    TeacherAnalyticsRead,
    TestPerformanceRead,
    TopicPerformanceRead,
)
from app.schemas.coding import (
    CodingCasePerformanceRead,
    CodingStudentDashboardRead,
    CodingStudentSummaryRead,
    CodingSubmissionRead,
)
from app.schemas.result import ResultRead


def _safe_rate(numerator: int | float, denominator: int | float) -> float:
    if not denominator:
        return 0.0
    return round((numerator / denominator) * 100, 2)


def _coding_pass_rate(submission) -> float:
    return _safe_rate(submission.passed_count, submission.total_count)


def _resolve_result_group(result) -> tuple[int | None, str | None]:
    if getattr(result, "student_group", None):
        return result.student_group_id, result.student_group.name
    if getattr(result, "test", None) and getattr(result.test, "group", None):
        return result.test.group_id, result.test.group.name
    return None, None


def build_teacher_analytics(*, tests: list, results: list) -> TeacherAnalyticsRead:
    """Build a teacher-facing analytics bundle from tests and results."""
    now = datetime.now(UTC)
    active_tests_count = sum(
        1
        for test in tests
        if ensure_utc(test.active_from) <= now <= ensure_utc(test.active_until)
    )
    average_score = round(sum(result.score for result in results) / len(results), 2) if results else 0.0
    pass_count = sum(1 for result in results if result.status == "pass")

    topic_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"attempts": 0, "correct": 0})
    student_stats: dict[str, dict] = defaultdict(
        lambda: {
            "scores": [],
            "latest_status": "pending",
            "group_id": None,
            "group_name": None,
            "topic_stats": defaultdict(lambda: {"attempts": 0, "correct": 0}),
        }
    )
    test_stats: dict[int, dict] = defaultdict(
        lambda: {"title": "", "scores": [], "pass_count": 0, "attempts": 0}
    )
    group_stats: dict[int, dict] = defaultdict(
        lambda: {"group_name": "", "scores": [], "pass_count": 0, "attempts": 0}
    )

    for result in results:
        answers = result.answers_json or []
        questions = result.test.questions_json if getattr(result, "test", None) else []

        student_entry = student_stats[result.student_name]
        student_entry["scores"].append(result.score)
        student_entry["latest_status"] = result.status
        student_entry["group_id"], student_entry["group_name"] = _resolve_result_group(result)

        test_entry = test_stats[result.test_id]
        test_entry["title"] = result.test.title if getattr(result, "test", None) else f"Test {result.test_id}"
        test_entry["scores"].append(result.score)
        test_entry["attempts"] += 1
        if result.status == "pass":
            test_entry["pass_count"] += 1

        result_group_id, result_group_name = _resolve_result_group(result)
        if result_group_id is not None:
            group_entry = group_stats[result_group_id]
            group_entry["group_name"] = result_group_name or "Unassigned group"
            group_entry["scores"].append(result.score)
            group_entry["attempts"] += 1
            if result.status == "pass":
                group_entry["pass_count"] += 1

        for index, question in enumerate(questions):
            topic = question.get("topic", "General")
            answer = answers[index] if index < len(answers) else None
            topic_stats[topic]["attempts"] += 1
            student_entry["topic_stats"][topic]["attempts"] += 1
            if answer is not None and answer == question.get("answer"):
                topic_stats[topic]["correct"] += 1
                student_entry["topic_stats"][topic]["correct"] += 1

    topic_performance = sorted(
        [
            TopicPerformanceRead(
                topic=topic,
                attempts=stats["attempts"],
                correct=stats["correct"],
                success_rate=_safe_rate(stats["correct"], stats["attempts"]),
            )
            for topic, stats in topic_stats.items()
        ],
        key=lambda item: (item.success_rate, item.attempts),
        reverse=True,
    )

    student_performance: list[StudentPerformanceRead] = []
    for student_name, stats in student_stats.items():
        ranked_topics = sorted(
            (
                (topic, _safe_rate(topic_stats_row["correct"], topic_stats_row["attempts"]))
                for topic, topic_stats_row in stats["topic_stats"].items()
            ),
            key=lambda row: row[1],
            reverse=True,
        )
        student_performance.append(
            StudentPerformanceRead(
                student_name=student_name,
                exams_taken=len(stats["scores"]),
                average_score=round(sum(stats["scores"]) / len(stats["scores"]), 2),
                latest_status=stats["latest_status"],
                strengths=[topic for topic, _ in ranked_topics[:2]],
                weaknesses=[topic for topic, _ in ranked_topics[-2:]],
                group_id=stats["group_id"],
                group_name=stats["group_name"],
            )
        )

    student_performance.sort(key=lambda item: (item.average_score, item.exams_taken), reverse=True)

    test_performance = sorted(
        [
            TestPerformanceRead(
                test_id=test_id,
                title=stats["title"],
                attempts=stats["attempts"],
                average_score=round(sum(stats["scores"]) / len(stats["scores"]), 2) if stats["scores"] else 0.0,
                pass_rate=_safe_rate(stats["pass_count"], stats["attempts"]),
            )
            for test_id, stats in test_stats.items()
        ],
        key=lambda item: (item.average_score, item.attempts),
        reverse=True,
    )

    group_performance = sorted(
        [
            GroupPerformanceRead(
                group_id=group_id,
                group_name=stats["group_name"],
                attempts=stats["attempts"],
                average_score=round(sum(stats["scores"]) / len(stats["scores"]), 2) if stats["scores"] else 0.0,
                pass_rate=_safe_rate(stats["pass_count"], stats["attempts"]),
            )
            for group_id, stats in group_stats.items()
        ],
        key=lambda item: (item.average_score, item.attempts),
        reverse=True,
    )

    recent_results = [ResultRead.from_model(result) for result in results[:8]]

    return TeacherAnalyticsRead(
        overview=OverviewMetricRead(
            tests_count=len(tests),
            active_tests_count=active_tests_count,
            submissions_count=len(results),
            average_score=average_score,
            pass_rate=_safe_rate(pass_count, len(results)),
        ),
        topic_performance=topic_performance,
        student_performance=student_performance,
        test_performance=test_performance,
        group_performance=group_performance,
        recent_results=recent_results,
    )


def build_group_students(*, group, results: list) -> list[GroupStudentRead]:
    """Build a student list scoped to a teacher group."""
    student_map: dict[str, dict] = defaultdict(
        lambda: {
            "scores": [],
            "pass_count": 0,
            "fail_count": 0,
            "cheat_count": 0,
            "latest_submission": None,
        }
    )

    for result in results:
        result_group_id, _ = _resolve_result_group(result)
        if result_group_id != group.id:
            continue

        item = student_map[result.student_name]
        item["scores"].append(result.score)
        if result.status == "pass":
            item["pass_count"] += 1
        elif result.status == "fail":
            item["fail_count"] += 1
        else:
            item["cheat_count"] += 1

        submitted_at = ensure_utc(result.submitted_at)
        if item["latest_submission"] is None or submitted_at > item["latest_submission"]:
            item["latest_submission"] = submitted_at

    rows = [
        GroupStudentRead(
            student_name=student_name,
            group_id=group.id,
            group_name=group.name,
            attempts=len(stats["scores"]),
            average_score=round(sum(stats["scores"]) / len(stats["scores"]), 2) if stats["scores"] else 0.0,
            pass_count=stats["pass_count"],
            fail_count=stats["fail_count"],
            cheat_count=stats["cheat_count"],
            latest_submission=stats["latest_submission"],
        )
        for student_name, stats in student_map.items()
    ]
    return sorted(rows, key=lambda item: (item.average_score, item.attempts), reverse=True)


def build_student_dashboard(*, student_name: str, group, results: list) -> StudentDashboardRead:
    """Build a detailed topic dashboard for a single student."""
    filtered_results = [
        result
        for result in results
        if result.student_name == student_name and _resolve_result_group(result)[0] == group.id
    ]

    topic_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"attempts": 0, "correct": 0})
    pass_count = sum(1 for result in filtered_results if result.status == "pass")
    fail_count = sum(1 for result in filtered_results if result.status == "fail")
    cheat_count = sum(1 for result in filtered_results if result.status == "cheat")

    for result in filtered_results:
        answers = result.answers_json or []
        questions = result.test.questions_json if getattr(result, "test", None) else []
        for index, question in enumerate(questions):
            topic = question.get("topic", "General")
            answer = answers[index] if index < len(answers) else None
            topic_stats[topic]["attempts"] += 1
            if answer is not None and answer == question.get("answer"):
                topic_stats[topic]["correct"] += 1

    topic_rows = sorted(
        [
            StudentTopicInsightRead(
                topic=topic,
                attempts=stats["attempts"],
                correct=stats["correct"],
                success_rate=_safe_rate(stats["correct"], stats["attempts"]),
            )
            for topic, stats in topic_stats.items()
        ],
        key=lambda item: (item.success_rate, item.attempts),
        reverse=True,
    )

    return StudentDashboardRead(
        student_name=student_name,
        group_id=group.id,
        group_name=group.name,
        attempts=len(filtered_results),
        average_score=round(sum(result.score for result in filtered_results) / len(filtered_results), 2)
        if filtered_results
        else 0.0,
        pass_count=pass_count,
        fail_count=fail_count,
        cheat_count=cheat_count,
        strengths=[item.topic for item in topic_rows[:2]],
        weaknesses=[item.topic for item in topic_rows[-2:]] if topic_rows else [],
        topic_performance=topic_rows,
        recent_results=[ResultRead.from_model(result) for result in filtered_results[:8]],
    )


def build_coding_student_summaries(*, challenge) -> list[CodingStudentSummaryRead]:
    """Build a list of students who submitted one coding challenge."""
    student_map: dict[str, dict] = defaultdict(
        lambda: {
            "rates": [],
            "best_rate": 0.0,
            "pass_count": 0,
            "fail_count": 0,
            "cheat_count": 0,
            "total_violations": 0,
            "latest_status": "pending",
            "latest_submission": None,
            "student_group_id": None,
            "student_group_name": None,
        }
    )

    sorted_submissions = sorted(
        getattr(challenge, "submissions", []) or [],
        key=lambda item: ensure_utc(item.submitted_at),
        reverse=True,
    )
    for submission in sorted_submissions:
        entry = student_map[submission.student_name]
        pass_rate = _coding_pass_rate(submission)
        entry["rates"].append(pass_rate)
        entry["best_rate"] = max(entry["best_rate"], pass_rate)
        entry["total_violations"] += submission.violations

        if entry["latest_submission"] is None:
            entry["latest_submission"] = ensure_utc(submission.submitted_at)
            entry["latest_status"] = submission.status
            if getattr(submission, "student_group", None):
                entry["student_group_id"] = submission.student_group_id
                entry["student_group_name"] = submission.student_group.name
            elif getattr(challenge, "group", None):
                entry["student_group_id"] = challenge.group_id
                entry["student_group_name"] = challenge.group.name

        if submission.status == "pass":
            entry["pass_count"] += 1
        elif submission.status == "fail":
            entry["fail_count"] += 1
        else:
            entry["cheat_count"] += 1

    rows = [
        CodingStudentSummaryRead(
            student_name=student_name,
            student_group_id=stats["student_group_id"],
            student_group_name=stats["student_group_name"],
            attempts=len(stats["rates"]),
            average_pass_rate=round(sum(stats["rates"]) / len(stats["rates"]), 2) if stats["rates"] else 0.0,
            best_pass_rate=stats["best_rate"],
            pass_count=stats["pass_count"],
            fail_count=stats["fail_count"],
            cheat_count=stats["cheat_count"],
            total_violations=stats["total_violations"],
            latest_status=stats["latest_status"],
            latest_submission=stats["latest_submission"],
        )
        for student_name, stats in student_map.items()
    ]
    return sorted(rows, key=lambda item: (item.average_pass_rate, item.attempts), reverse=True)


def build_coding_student_dashboard(*, challenge, student_name: str) -> CodingStudentDashboardRead:
    """Build a detailed dashboard for one student inside one coding challenge."""
    submissions = sorted(
        [
            submission
            for submission in getattr(challenge, "submissions", []) or []
            if submission.student_name == student_name
        ],
        key=lambda item: ensure_utc(item.submitted_at),
        reverse=True,
    )

    case_stats = [
        {
            "label": f"Case {index + 1}",
            "input": case["input"],
            "expected_output": case["expected_output"],
            "is_hidden": case.get("is_hidden", False),
            "attempts": 0,
            "pass_count": 0,
        }
        for index, case in enumerate(challenge.test_cases_json)
    ]

    if not submissions:
        return CodingStudentDashboardRead(
            challenge_id=challenge.id,
            challenge_title=challenge.title,
            student_name=student_name,
            attempts=0,
            average_pass_rate=0.0,
            best_pass_rate=0.0,
            pass_count=0,
            fail_count=0,
            cheat_count=0,
            total_violations=0,
            latest_status="pending",
            case_performance=[],
            recent_submissions=[],
        )

    for submission in submissions:
        for index, case_result in enumerate(submission.results_json or []):
            if index >= len(case_stats):
                continue
            case_stats[index]["attempts"] += 1
            if case_result.get("passed"):
                case_stats[index]["pass_count"] += 1

    latest_submission = submissions[0]
    latest_group = (
        latest_submission.student_group
        if getattr(latest_submission, "student_group", None)
        else challenge.group if getattr(challenge, "group", None) else None
    )
    pass_count = sum(1 for submission in submissions if submission.status == "pass")
    fail_count = sum(1 for submission in submissions if submission.status == "fail")
    cheat_count = sum(1 for submission in submissions if submission.status == "cheat")
    rates = [_coding_pass_rate(submission) for submission in submissions]

    return CodingStudentDashboardRead(
        challenge_id=challenge.id,
        challenge_title=challenge.title,
        student_name=student_name,
        student_group_id=latest_submission.student_group_id or (latest_group.id if latest_group else None),
        student_group_name=latest_group.name if latest_group else None,
        attempts=len(submissions),
        average_pass_rate=round(sum(rates) / len(rates), 2) if rates else 0.0,
        best_pass_rate=max(rates) if rates else 0.0,
        pass_count=pass_count,
        fail_count=fail_count,
        cheat_count=cheat_count,
        total_violations=sum(submission.violations for submission in submissions),
        latest_status=latest_submission.status,
        latest_submission=ensure_utc(latest_submission.submitted_at),
        case_performance=[
            CodingCasePerformanceRead(
                label=item["label"],
                input=item["input"],
                expected_output=item["expected_output"],
                is_hidden=item["is_hidden"],
                attempts=item["attempts"],
                pass_count=item["pass_count"],
                pass_rate=_safe_rate(item["pass_count"], item["attempts"]),
            )
            for item in case_stats
        ],
        recent_submissions=[CodingSubmissionRead.from_model(submission) for submission in submissions[:8]],
    )


def build_admin_overview(*, users: list[User], tests: list, results: list) -> AdminOverviewRead:
    """Build an admin-facing overview of the whole system."""
    teacher_rows: list[AdminTeacherRead] = []
    user_rows: list[AdminUserRead] = []

    for user in users:
        teacher_tests = getattr(user, "tests", []) or []
        teacher_results = [result for test in teacher_tests for result in getattr(test, "results", [])]
        average_score = (
            round(sum(result.score for result in teacher_results) / len(teacher_results), 2)
            if teacher_results
            else 0.0
        )
        pass_rate = _safe_rate(sum(1 for result in teacher_results if result.status == "pass"), len(teacher_results))

        user_row = AdminUserRead(
            id=user.id,
            name=user.name,
            email=user.email,
            role=user.role,
            tests_count=len(teacher_tests),
            submissions_count=len(teacher_results),
            average_score=average_score,
        )
        user_rows.append(user_row)

        if user.role == UserRole.teacher:
            teacher_rows.append(
                AdminTeacherRead(
                    teacher_id=user.id,
                    teacher_name=user.name,
                    email=user.email,
                    tests_count=len(teacher_tests),
                    submissions_count=len(teacher_results),
                    average_score=average_score,
                    pass_rate=pass_rate,
                )
            )

    student_map: dict[str, dict] = defaultdict(lambda: {"scores": [], "submitted_at": None})
    for result in results:
        student_entry = student_map[result.student_name]
        student_entry["scores"].append(result.score)
        submitted_at = ensure_utc(result.submitted_at)
        if student_entry["submitted_at"] is None or submitted_at > student_entry["submitted_at"]:
            student_entry["submitted_at"] = submitted_at

    students = sorted(
        [
            AdminStudentRead(
                student_name=student_name,
                attempts=len(stats["scores"]),
                average_score=round(sum(stats["scores"]) / len(stats["scores"]), 2),
                most_recent_submission=stats["submitted_at"],
            )
            for student_name, stats in student_map.items()
        ],
        key=lambda item: (item.average_score, item.attempts),
        reverse=True,
    )

    return AdminOverviewRead(
        counts=AdminCountsRead(
            users_count=len(users),
            teachers_count=sum(1 for user in users if user.role == UserRole.teacher),
            admins_count=sum(1 for user in users if user.role == UserRole.admin),
            groups_count=len({test.group_id for test in tests if test.group_id is not None}),
            tests_count=len(tests),
            submissions_count=len(results),
        ),
        users=user_rows,
        teachers=sorted(teacher_rows, key=lambda item: (item.average_score, item.submissions_count), reverse=True),
        students=students,
        recent_results=[ResultRead.from_model(result) for result in results[:10]],
    )
