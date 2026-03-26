"""Group scheduling tests."""

from datetime import UTC, datetime, timedelta

import pytest


@pytest.mark.asyncio
async def test_teacher_can_create_group_and_assign_test(client, teacher_token, active_test_payload):
    now = datetime.now(UTC)
    group_response = await client.post(
        "/groups",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "name": "Group A",
            "class_weekday": now.weekday(),
            "starts_on": (now.date() - timedelta(days=2)).isoformat(),
            "ends_on": (now.date() + timedelta(days=2)).isoformat(),
            "timezone": "UTC",
        },
    )
    assert group_response.status_code == 201
    group = group_response.json()

    payload = {**active_test_payload, "group_id": group["id"]}
    test_response = await client.post(
        "/tests",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json=payload,
    )
    assert test_response.status_code == 201
    test_data = test_response.json()
    assert test_data["group_id"] == group["id"]
    assert test_data["group_name"] == "Group A"


@pytest.mark.asyncio
async def test_public_link_is_blocked_outside_group_weekday(client, teacher_token, active_test_payload):
    now = datetime.now(UTC)
    current_weekday = now.weekday()
    blocked_weekday = (current_weekday + 1) % 7

    group_response = await client.post(
        "/groups",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "name": "Group B",
            "class_weekday": blocked_weekday,
            "starts_on": (now.date() - timedelta(days=2)).isoformat(),
            "ends_on": (now.date() + timedelta(days=2)).isoformat(),
            "timezone": "UTC",
        },
    )
    group_id = group_response.json()["id"]

    payload = {**active_test_payload, "group_id": group_id}
    test_response = await client.post(
        "/tests",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json=payload,
    )
    test_link = test_response.json()["link_uuid"]

    public_response = await client.get(f"/test/{test_link}")
    assert public_response.status_code == 404

    list_response = await client.get(
        "/tests",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert list_response.status_code == 200
    tests = list_response.json()
    assert tests[0]["is_active"] is False


@pytest.mark.asyncio
async def test_group_student_dashboard_uses_selected_student_group(client, teacher_token, active_test_payload):
    now = datetime.now(UTC)
    group_response = await client.post(
        "/groups",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "name": "Python Batch",
            "class_weekday": now.weekday(),
            "starts_on": (now.date() - timedelta(days=1)).isoformat(),
            "ends_on": (now.date() + timedelta(days=10)).isoformat(),
            "timezone": "UTC",
        },
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    test_response = await client.post(
        "/tests",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json=active_test_payload,
    )
    test_id = test_response.json()["id"]

    submit_response = await client.post(
        f"/submit/{test_id}",
        json={
            "student_name": "Ali Valiyev",
            "student_group_id": group_id,
            "answers": [1, 1],
            "violations": 0,
        },
    )
    assert submit_response.status_code == 201

    students_response = await client.get(
        f"/results/groups/{group_id}/students",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert students_response.status_code == 200
    students = students_response.json()
    assert students[0]["student_name"] == "Ali Valiyev"
    assert students[0]["group_name"] == "Python Batch"

    dashboard_response = await client.get(
        f"/results/student-dashboard?student_name=Ali%20Valiyev&group_id={group_id}",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert dashboard_response.status_code == 200
    dashboard = dashboard_response.json()
    assert dashboard["student_name"] == "Ali Valiyev"
    assert dashboard["group_name"] == "Python Batch"
    assert dashboard["attempts"] == 1
