"""Submission flow tests."""

import pytest


@pytest.mark.asyncio
async def test_submission_is_graded_server_side(client, teacher_token, active_test_payload):
    create_response = await client.post(
        "/tests",
        json=active_test_payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    test_id = create_response.json()["id"]

    public_response = await client.get(f"/test/{create_response.json()['link_uuid']}")
    assert public_response.status_code == 200

    submit_response = await client.post(
        f"/submit/{test_id}",
        json={"student_name": "Jane Doe", "answers": [1, 1], "violations": 0},
    )

    assert submit_response.status_code == 201
    body = submit_response.json()
    assert body["score"] == 100
    assert body["status"] == "pass"
    assert body["answers_json"] == [1, 1]


@pytest.mark.asyncio
async def test_submission_fails_after_too_many_violations(client, teacher_token, active_test_payload):
    create_response = await client.post(
        "/tests",
        json=active_test_payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    test_id = create_response.json()["id"]

    submit_response = await client.post(
        f"/submit/{test_id}",
        json={"student_name": "Cheater", "answers": [1, 1], "violations": 4},
    )

    assert submit_response.status_code == 201
    body = submit_response.json()
    assert body["score"] == 0
    assert body["status"] == "fail"
