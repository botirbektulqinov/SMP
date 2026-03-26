"""Coding challenge API tests."""

from datetime import UTC, datetime, timedelta

import pytest


@pytest.mark.asyncio
async def test_teacher_can_run_and_submit_coding_challenge_with_list_input(client, teacher_token):
    now = datetime.now(UTC)
    payload = {
        "title": "Sum a List",
        "description": "Return the sum of a single list argument.",
        "function_name": "solve",
        "starter_code": "def solve(nums):\n    return sum(nums)\n",
        "duration_minutes": 20,
        "active_from": (now - timedelta(minutes=5)).isoformat(),
        "active_until": (now + timedelta(hours=1)).isoformat(),
        "group_id": None,
        "test_cases_json": [
            {"input": "[2, 3]", "expected_output": "5", "is_hidden": False},
            {"input": "[10, -1]", "expected_output": "9", "is_hidden": True},
        ],
    }
    create_response = await client.post(
        "/coding-challenges",
        json=payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert create_response.status_code == 201
    challenge = create_response.json()
    assert challenge["function_name"] == "solve"

    public_response = await client.get(f"/coding/{challenge['link_uuid']}")
    assert public_response.status_code == 200
    public_payload = public_response.json()
    assert public_payload["visible_test_cases"][0]["input"] == "[2, 3]"
    assert len(public_payload["visible_test_cases"]) == 1

    run_response = await client.post(
        f"/coding/run/{challenge['id']}",
        json={
            "student_name": "Azizbek",
            "student_group_id": None,
            "code": "def solve(nums):\n    return sum(nums)\n",
        },
    )
    assert run_response.status_code == 200
    run_result = run_response.json()
    assert run_result["passed_count"] == 1
    assert run_result["total_count"] == 1
    assert run_result["results_json"][0]["input"] == "[2, 3]"

    submit_response = await client.post(
        f"/coding/submit/{challenge['id']}",
        json={
            "student_name": "Azizbek",
            "student_group_id": None,
            "code": "def solve(nums):\n    return sum(nums)\n",
            "violations": 0,
        },
    )
    assert submit_response.status_code == 201
    submission = submit_response.json()
    assert submission["passed_count"] == 2
    assert submission["status"] == "pass"
    assert submission["violations"] == 0

    students_response = await client.get(
        f"/coding-challenges/{challenge['id']}/students",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert students_response.status_code == 200
    students_payload = students_response.json()
    assert students_payload[0]["student_name"] == "Azizbek"

    dashboard_response = await client.get(
        f"/coding-challenges/{challenge['id']}/students/Azizbek/dashboard",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert dashboard_response.status_code == 200
    dashboard_payload = dashboard_response.json()
    assert dashboard_payload["attempts"] == 1
    assert dashboard_payload["average_pass_rate"] == 100.0


@pytest.mark.asyncio
async def test_coding_submission_is_marked_cheat_after_too_many_violations(client, teacher_token):
    now = datetime.now(UTC)
    payload = {
        "title": "Single Value",
        "description": "Return the same value back.",
        "function_name": "solve",
        "starter_code": "def solve(nums):\n    return nums\n",
        "duration_minutes": 20,
        "active_from": (now - timedelta(minutes=5)).isoformat(),
        "active_until": (now + timedelta(hours=1)).isoformat(),
        "group_id": None,
        "test_cases_json": [
            {"input": "[1, 2, 3]", "expected_output": "[1, 2, 3]", "is_hidden": False},
        ],
    }
    create_response = await client.post(
        "/coding-challenges",
        json=payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    challenge = create_response.json()

    submit_response = await client.post(
        f"/coding/submit/{challenge['id']}",
        json={
            "student_name": "Azizbek",
            "student_group_id": None,
            "code": "def solve(nums):\n    return nums\n",
            "violations": 4,
        },
    )
    assert submit_response.status_code == 201
    submission = submit_response.json()
    assert submission["status"] == "cheat"
    assert submission["passed_count"] == 0
    assert submission["violations"] == 4


@pytest.mark.asyncio
async def test_run_returns_short_syntax_error_message(client, teacher_token):
    now = datetime.now(UTC)
    payload = {
        "title": "Syntax Test",
        "description": "Check that syntax errors are summarized briefly.",
        "function_name": "solve",
        "starter_code": "def solve(nums):\n    return sum(nums)\n",
        "duration_minutes": 20,
        "active_from": (now - timedelta(minutes=5)).isoformat(),
        "active_until": (now + timedelta(hours=1)).isoformat(),
        "group_id": None,
        "test_cases_json": [
            {"input": "[1, 2, 3]", "expected_output": "6", "is_hidden": False},
        ],
    }
    create_response = await client.post(
        "/coding-challenges",
        json=payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    challenge = create_response.json()

    run_response = await client.post(
        f"/coding/run/{challenge['id']}",
        json={
            "student_name": "Azizbek",
            "student_group_id": None,
            "code": "def solve(nums)\n    return sum(nums)\n",
        },
    )
    assert run_response.status_code == 200
    run_result = run_response.json()
    assert "SyntaxError" in run_result["results_json"][0]["error"]
    assert "Traceback" not in run_result["results_json"][0]["error"]


@pytest.mark.asyncio
async def test_group_scheduled_coding_challenge_is_not_marked_active_outside_group_weekday(client, teacher_token):
    now = datetime.now(UTC)
    blocked_weekday = (now.weekday() + 1) % 7

    group_response = await client.post(
        "/groups",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "name": "Blocked Coding Group",
            "class_weekday": blocked_weekday,
            "starts_on": (now.date() - timedelta(days=2)).isoformat(),
            "ends_on": (now.date() + timedelta(days=2)).isoformat(),
            "timezone": "UTC",
        },
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    create_response = await client.post(
        "/coding-challenges",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "title": "Blocked Coding",
            "description": "Should not be active outside the group weekday.",
            "function_name": "solve",
            "starter_code": "def solve(nums):\n    return sum(nums)\n",
            "duration_minutes": 20,
            "active_from": (now - timedelta(minutes=5)).isoformat(),
            "active_until": (now + timedelta(hours=1)).isoformat(),
            "group_id": group_id,
            "test_cases_json": [
                {"input": "[1, 2, 3]", "expected_output": "6", "is_hidden": False},
            ],
        },
    )
    assert create_response.status_code == 201

    list_response = await client.get(
        "/coding-challenges",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert list_response.status_code == 200
    challenges = list_response.json()
    assert challenges[0]["is_active"] is False


@pytest.mark.asyncio
async def test_teacher_can_update_scheduled_coding_challenge_to_active(client, teacher_token):
    now = datetime.now(UTC)
    create_response = await client.post(
        "/coding-challenges",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "title": "Future Coding",
            "description": "Will be moved into the active window.",
            "function_name": "solve",
            "starter_code": "def solve(nums):\n    return sum(nums)\n",
            "duration_minutes": 20,
            "active_from": (now + timedelta(days=1)).isoformat(),
            "active_until": (now + timedelta(days=2)).isoformat(),
            "group_id": None,
            "test_cases_json": [
                {"input": "[1, 2, 3]", "expected_output": "6", "is_hidden": False},
            ],
        },
    )
    assert create_response.status_code == 201
    challenge = create_response.json()

    update_response = await client.put(
        f"/coding-challenges/{challenge['id']}",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "title": challenge["title"],
            "description": challenge["description"],
            "function_name": challenge["function_name"],
            "starter_code": challenge["starter_code"],
            "duration_minutes": challenge["duration_minutes"],
            "active_from": (now - timedelta(minutes=5)).isoformat(),
            "active_until": (now + timedelta(hours=1)).isoformat(),
            "group_id": None,
            "test_cases_json": challenge["test_cases_json"],
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["is_active"] is True

    public_response = await client.get(f"/coding/{challenge['link_uuid']}")
    assert public_response.status_code == 200


@pytest.mark.asyncio
async def test_coding_submission_is_saved_to_selected_student_group(client, teacher_token):
    now = datetime.now(UTC)
    group_response = await client.post(
        "/groups",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "name": "Python Group",
            "class_weekday": now.weekday(),
            "starts_on": (now.date() - timedelta(days=1)).isoformat(),
            "ends_on": (now.date() + timedelta(days=5)).isoformat(),
            "timezone": "UTC",
        },
    )
    assert group_response.status_code == 201
    group = group_response.json()

    create_response = await client.post(
        "/coding-challenges",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "title": "Grouped Coding",
            "description": "Student group should be persisted on submit.",
            "function_name": "solve",
            "starter_code": "def solve(nums):\n    return sum(nums)\n",
            "duration_minutes": 20,
            "active_from": (now - timedelta(minutes=5)).isoformat(),
            "active_until": (now + timedelta(hours=1)).isoformat(),
            "group_id": None,
            "test_cases_json": [
                {"input": "[1, 2, 3]", "expected_output": "6", "is_hidden": False},
            ],
        },
    )
    assert create_response.status_code == 201
    challenge = create_response.json()

    submit_response = await client.post(
        f"/coding/submit/{challenge['id']}",
        json={
            "student_name": "Azizbek",
            "student_group_id": group["id"],
            "code": "def solve(nums):\n    return sum(nums)\n",
            "violations": 0,
        },
    )
    assert submit_response.status_code == 201
    submission = submit_response.json()
    assert submission["student_group_id"] == group["id"]
    assert submission["student_group_name"] == "Python Group"
