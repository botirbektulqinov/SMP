"""Authentication API tests."""

import pytest


@pytest.mark.asyncio
async def test_register_teacher(client):
    response = await client.post(
        "/auth/register",
        json={
            "name": "Teacher One",
            "email": "teacher1@example.com",
            "password": "StrongPass123",
            "role": "teacher",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "teacher1@example.com"
    assert data["role"] == "teacher"


@pytest.mark.asyncio
async def test_login_returns_bearer_token(client):
    await client.post(
        "/auth/register",
        json={
            "name": "Teacher Two",
            "email": "teacher2@example.com",
            "password": "StrongPass123",
            "role": "teacher",
        },
    )

    response = await client.post(
        "/auth/login",
        json={"email": "teacher2@example.com", "password": "StrongPass123"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
