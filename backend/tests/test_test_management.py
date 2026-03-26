"""Teacher test management tests."""

from io import BytesIO

import pytest


@pytest.mark.asyncio
async def test_teacher_can_create_and_list_tests(client, teacher_token, active_test_payload):
    create_response = await client.post(
        "/tests",
        json=active_test_payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["link_uuid"]
    assert created["question_count"] == 2

    list_response = await client.get(
        "/tests",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert list_response.status_code == 200
    tests = list_response.json()
    assert len(tests) == 1
    assert tests[0]["title"] == active_test_payload["title"]


@pytest.mark.asyncio
async def test_teacher_can_view_results_for_owned_tests(client, teacher_token, active_test_payload):
    create_response = await client.post(
        "/tests",
        json=active_test_payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    test_id = create_response.json()["id"]

    await client.post(
        f"/submit/{test_id}",
        json={"student_name": "Student One", "answers": [1, 1], "violations": 0},
    )

    results_response = await client.get(
        "/results",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert results_response.status_code == 200
    results = results_response.json()
    assert len(results) == 1
    assert results[0]["student_name"] == "Student One"
    assert results[0]["test"]["title"] == active_test_payload["title"]


@pytest.mark.asyncio
async def test_teacher_analytics_and_import_preview(client, teacher_token, active_test_payload):
    create_response = await client.post(
        "/tests",
        json=active_test_payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    test_id = create_response.json()["id"]

    await client.post(
        f"/submit/{test_id}",
        json={"student_name": "Student One", "answers": [1, 1], "violations": 0},
    )
    await client.post(
        f"/submit/{test_id}",
        json={"student_name": "Student Two", "answers": [1, 0], "violations": 0},
    )

    analytics_response = await client.get(
        "/results/analytics",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert analytics_response.status_code == 200
    analytics = analytics_response.json()
    assert analytics["overview"]["submissions_count"] == 2
    assert analytics["student_performance"][0]["student_name"] == "Student One"
    assert analytics["topic_performance"]

    import_payload = BytesIO(
        b"Title: Imported Basics\nQuestion: What is 5 + 5?\nTopic: Math\nA) 8\nB) 10\nC) 12\nAnswer: B\n"
    )
    import_response = await client.post(
        "/tests/import",
        headers={"Authorization": f"Bearer {teacher_token}"},
        files={"file": ("questions.txt", import_payload, "text/plain")},
    )
    assert import_response.status_code == 200
    preview = import_response.json()
    assert preview["title"] == "Imported Basics"
    assert preview["detected_question_count"] == 1
    assert preview["questions_json"][0]["topic"] == "Math"


@pytest.mark.asyncio
async def test_import_reads_answer_key_section(client, teacher_token):
    import_payload = BytesIO(
        (
            "Python OOP Test\n"
            "1) OOP nimani anglatadi?\n"
            "A) Variant 1\n"
            "B) Variant 2\n"
            "C) Variant 3\n"
            "D) Variant 4\n"
            "2) __init__ metodining vazifasi nima?\n"
            "A) A variant\n"
            "B) B variant\n"
            "C) C variant\n"
            "D) D variant\n"
            "Javoblar kaliti\n"
            "1) B\n"
            "2) C\n"
        ).encode("utf-8")
    )
    import_response = await client.post(
        "/tests/import",
        headers={"Authorization": f"Bearer {teacher_token}"},
        files={"file": ("answer-key.txt", import_payload, "text/plain")},
    )

    assert import_response.status_code == 200
    preview = import_response.json()
    assert preview["detected_question_count"] == 2
    assert preview["questions_json"][0]["answer"] == 1
    assert preview["questions_json"][1]["answer"] == 2


@pytest.mark.asyncio
async def test_admin_overview_returns_user_and_teacher_data(client, admin_token, teacher_token, active_test_payload):
    create_response = await client.post(
        "/tests",
        json=active_test_payload,
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    test_id = create_response.json()["id"]
    await client.post(
        f"/submit/{test_id}",
        json={"student_name": "Student One", "answers": [1, 1], "violations": 0},
    )

    response = await client.get(
        "/admin/overview",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["counts"]["users_count"] == 2
    assert body["counts"]["teachers_count"] == 1
    assert body["counts"]["admins_count"] == 1
    assert body["teachers"][0]["teacher_name"] == "Teacher One"
