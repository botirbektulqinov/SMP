"""Submission grading logic."""

from app.models.result import ResultStatus


def calculate_submission_outcome(
    *,
    questions: list[dict],
    answers: list[int | None],
    violations: int,
    max_allowed_violations: int,
    passing_score_percent: int,
) -> tuple[int, str]:
    """Calculate a final score and status from submitted answers."""
    if violations > max_allowed_violations:
        return 0, ResultStatus.failed.value

    correct_answers = 0
    for index, question in enumerate(questions):
        submitted_answer = answers[index] if index < len(answers) else None
        if submitted_answer is not None and submitted_answer == question["answer"]:
            correct_answers += 1

    if not questions:
        return 0, ResultStatus.failed.value

    score_percent = int((correct_answers / len(questions)) * 100)
    status = (
        ResultStatus.passed.value
        if score_percent >= passing_score_percent
        else ResultStatus.failed.value
    )
    return score_percent, status
