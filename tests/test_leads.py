
def get_auth_headers(client, email, password):
    response = client.post(
        "/auth/login",
        data={"username": email, "password": password}
    )
    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def create_lead(client, headers, customer_name="ABC Customer",
                assigned_to=None, status="new", **overrides):
    payload = {
        "customer_name": customer_name,
        "email": f"{customer_name.lower().replace(' ', '')}@example.com",
        "phone": "9876543210",
        "company_name": "ABC Engineering",
        "source": "Website",
        "status": status,
        "notes": "Test lead",
        "assigned_to": assigned_to
    }

    payload.update(overrides)

    return client.post(
        "/leads/",
        headers=headers,
        json=payload
    )


# --------------------------------------------------
# CREATE LEAD TESTS
# --------------------------------------------------

def test_admin_can_create_lead(client, admin_user):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    response = create_lead(client, headers)

    assert response.status_code == 201

    data = response.json()

    assert data["customer_name"] == "ABC Customer"
    assert data["status"] == "new"
    assert data["created_by"] == admin_user.id
    assert data["assigned_to"] is None


def test_admin_can_create_and_assign_lead(
    client, admin_user, agent_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    response = create_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    assert response.status_code == 201
    assert response.json()["assigned_to"] == agent_user.id


def test_agent_cannot_create_lead(client, agent_user):
    headers = get_auth_headers(client, "agent@gmail.com", "Agent123!")

    response = create_lead(client, headers)

    assert response.status_code == 403


def test_admin_cannot_assign_lead_to_nonexistent_user(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    response = create_lead(
        client,
        headers,
        assigned_to=99999
    )

    assert response.status_code == 404


def test_admin_cannot_assign_lead_to_another_admin(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    response = create_lead(
        client,
        headers,
        assigned_to=admin_user.id
    )

    assert response.status_code == 400


def test_admin_cannot_assign_lead_to_inactive_agent(
    client, admin_user, agent_user, db
):
    agent_user.is_active = False
    db.commit()

    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    response = create_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    assert response.status_code == 400


# --------------------------------------------------
# LIST LEAD TESTS
# --------------------------------------------------

def test_admin_can_list_all_leads(
    client, admin_user, agent_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    create_lead(
        client, headers,
        customer_name="Lead One",
        assigned_to=agent_user.id
    )

    create_lead(
        client, headers,
        customer_name="Lead Two"
    )

    response = client.get("/leads/", headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_agent_can_only_see_assigned_leads(
    client, admin_user, agent_user, db
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    create_lead(
        client, admin_headers,
        customer_name="Assigned Lead",
        assigned_to=agent_user.id
    )

    create_lead(
        client, admin_headers,
        customer_name="Unassigned Lead"
    )

    response = client.get("/leads/", headers=agent_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["customer_name"] == "Assigned Lead"


def test_filter_leads_by_status(
    client, admin_user, agent_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    create_lead(
        client, headers,
        customer_name="New Lead",
        status="new"
    )

    create_lead(
        client, headers,
        customer_name="Qualified Lead",
        status="qualified"
    )

    response = client.get(
        "/leads/?status=qualified",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "qualified"


def test_search_leads(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    create_lead(
        client, headers,
        customer_name="Unique Search Customer"
    )

    create_lead(
        client, headers,
        customer_name="Different Customer"
    )

    response = client.get(
        "/leads/?search=Unique Search",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["customer_name"] == "Unique Search Customer"


def test_lead_pagination(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    for number in range(3):
        create_lead(
            client,
            headers,
            customer_name=f"Pagination Lead {number}"
        )

    response = client.get(
        "/leads/?skip=0&limit=2",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# --------------------------------------------------
# GET SINGLE LEAD TESTS
# --------------------------------------------------

def test_admin_can_get_lead(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    created = create_lead(client, headers)
    lead_id = created.json()["id"]

    response = client.get(
        f"/leads/{lead_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == lead_id


def test_assigned_agent_can_get_lead(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    created = create_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    lead_id = created.json()["id"]

    response = client.get(
        f"/leads/{lead_id}",
        headers=agent_headers
    )

    assert response.status_code == 200


def test_agent_cannot_get_unassigned_lead(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    created = create_lead(client, admin_headers)
    lead_id = created.json()["id"]

    response = client.get(
        f"/leads/{lead_id}",
        headers=agent_headers
    )

    assert response.status_code == 403


def test_get_nonexistent_lead_returns_404(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    response = client.get(
        "/leads/99999",
        headers=headers
    )

    assert response.status_code == 404


# --------------------------------------------------
# UPDATE LEAD TESTS
# --------------------------------------------------

def test_admin_can_update_lead(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    created = create_lead(client, headers)
    lead_id = created.json()["id"]

    response = client.patch(
        f"/leads/{lead_id}",
        headers=headers,
        json={
            "customer_name": "Updated Customer",
            "status": "contacted"
        }
    )

    assert response.status_code == 200
    assert response.json()["customer_name"] == "Updated Customer"
    assert response.json()["status"] == "contacted"


def test_assigned_agent_can_update_lead(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    created = create_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    lead_id = created.json()["id"]

    response = client.patch(
        f"/leads/{lead_id}",
        headers=agent_headers,
        json={"status": "contacted"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "contacted"


def test_agent_cannot_update_unassigned_lead(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    created = create_lead(client, admin_headers)
    lead_id = created.json()["id"]

    response = client.patch(
        f"/leads/{lead_id}",
        headers=agent_headers,
        json={"status": "contacted"}
    )

    assert response.status_code == 403


def test_agent_cannot_reassign_lead(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    created = create_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    lead_id = created.json()["id"]

    response = client.patch(
        f"/leads/{lead_id}",
        headers=agent_headers,
        json={"assigned_to": None}
    )

    assert response.status_code == 403


def test_admin_can_reassign_lead(
    client, admin_user, agent_user, db
):
    second_agent = type(agent_user)(
        full_name="Second Agent",
        email="secondagent@example.com",
        hashed_password=agent_user.hashed_password,
        role="agent",
        is_active=True
    )

    db.add(second_agent)
    db.commit()
    db.refresh(second_agent)

    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    created = create_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    lead_id = created.json()["id"]

    response = client.patch(
        f"/leads/{lead_id}",
        headers=headers,
        json={"assigned_to": second_agent.id}
    )

    assert response.status_code == 200
    assert response.json()["assigned_to"] == second_agent.id


def test_empty_lead_update_returns_400(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    created = create_lead(client, headers)
    lead_id = created.json()["id"]

    response = client.patch(
        f"/leads/{lead_id}",
        headers=headers,
        json={}
    )

    assert response.status_code == 400


def test_cannot_update_lead_customer_name_to_null(
    client, admin_user
):
    headers = get_auth_headers(client, "admin@gmail.com", "admin123")

    created = create_lead(client, headers)
    lead_id = created.json()["id"]

    response = client.patch(
        f"/leads/{lead_id}",
        headers=headers,
        json={"customer_name": None}
    )

    assert response.status_code == 422


# --------------------------------------------------
# AUTHENTICATION TESTS
# --------------------------------------------------

def test_unauthenticated_user_cannot_list_leads(client):
    response = client.get("/leads/")
    assert response.status_code == 401


def test_unauthenticated_user_cannot_create_lead(client):
    response = client.post(
        "/leads/",
        json={
            "customer_name": "Unauthorized Lead",
            "phone": "9876543210"
        }
    )

    assert response.status_code == 401
