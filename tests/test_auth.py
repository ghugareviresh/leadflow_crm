
def test_login_with_valid_credentials(client, admin_user):
    response = client.post(
        "/auth/login",
        data={
            "username": "admin@gmail.com",
            "password": "admin123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_with_invalid_password(client, admin_user):
    response = client.post(
        "/auth/login",
        data={
            "username": "admin@gmail.com",
            "password": "wrong_password"
        }
    )

    assert response.status_code == 401


def test_get_current_user_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_get_current_user_with_valid_token(client, admin_user):
    login_response = client.post(
        "/auth/login",
        data={
            "username": "admin@gmail.com",
            "password": "admin123"
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "admin@gmail.com"
    assert response.json()["role"] == "admin"
