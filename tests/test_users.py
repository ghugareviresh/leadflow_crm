
def get_auth_headers(client, email, password):
    response = client.post(
        "/auth/login",
        data={
            "username": email,
            "password": password
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


# --------------------------------------------------
# USER CREATION AND RETRIEVAL TESTS
# --------------------------------------------------

def test_admin_can_create_agent(client, admin_user):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.post(
        "/users/",
        headers=headers,
        json={
            "full_name": "Rahul Sharma",
            "email": "rahul@example.com",
            "password": "Rahul123!",
            "role": "agent"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["full_name"] == "Rahul Sharma"
    assert data["email"] == "rahul@example.com"
    assert data["role"] == "agent"
    assert data["is_active"] is True


def test_admin_can_list_users(client, admin_user):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.get(
        "/users/",
        headers=headers
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)

    emails = [user["email"] for user in response.json()]

    assert "admin@gmail.com" in emails


def test_admin_can_get_specific_user(client, admin_user):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.get(
        f"/users/{admin_user.id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["email"] == "admin@gmail.com"
    assert response.json()["role"] == "admin"


def test_agent_cannot_create_user(client, agent_user):
    headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    response = client.post(
        "/users/",
        headers=headers,
        json={
            "full_name": "Another Agent",
            "email": "another@example.com",
            "password": "Another123!",
            "role": "agent"
        }
    )

    assert response.status_code == 403


def test_duplicate_email_is_rejected(client, admin_user):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.post(
        "/users/",
        headers=headers,
        json={
            "full_name": "Duplicate Admin",
            "email": "admin@gmail.com",
            "password": "Duplicate123!",
            "role": "agent"
        }
    )

    assert response.status_code == 409


def test_unauthenticated_user_cannot_access_users(client):
    response = client.get("/users/")

    assert response.status_code == 401


# --------------------------------------------------
# USER UPDATE TESTS
# --------------------------------------------------

def test_admin_can_change_agent_role(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.patch(
        f"/users/{agent_user.id}",
        headers=headers,
        json={
            "role": "admin"
        }
    )

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_admin_can_deactivate_agent(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.patch(
        f"/users/{agent_user.id}",
        headers=headers,
        json={
            "is_active": False
        }
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_admin_cannot_deactivate_own_account(
    client, admin_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.patch(
        f"/users/{admin_user.id}",
        headers=headers,
        json={
            "is_active": False
        }
    )

    assert response.status_code == 400


def test_admin_cannot_change_own_role(
    client, admin_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.patch(
        f"/users/{admin_user.id}",
        headers=headers,
        json={
            "role": "agent"
        }
    )

    assert response.status_code == 400


def test_update_nonexistent_user_returns_404(
    client, admin_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.patch(
        "/users/99999",
        headers=headers,
        json={
            "is_active": False
        }
    )

    assert response.status_code == 404


def test_empty_user_update_returns_400(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.patch(
        f"/users/{agent_user.id}",
        headers=headers,
        json={}
    )

    assert response.status_code == 400


def test_agent_cannot_update_users(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    response = client.patch(
        f"/users/{admin_user.id}",
        headers=headers,
        json={
            "is_active": False
        }
    )

    assert response.status_code == 403
