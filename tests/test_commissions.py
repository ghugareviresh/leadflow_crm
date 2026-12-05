
from decimal import Decimal

from app.core.security import hash_password
from app.models.commission_rule import CommissionRule
from app.models.user import User


# ==================================================
# HELPER FUNCTIONS
# ==================================================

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


def add_active_commission_rules(db, admin_user):
    rules = [
        CommissionRule(
            min_amount=Decimal("0.00"),
            max_amount=Decimal("999.99"),
            percentage=Decimal("3.00"),
            version=2,
            is_active=True,
            created_by=admin_user.id
        ),
        CommissionRule(
            min_amount=Decimal("1000.00"),
            max_amount=Decimal("4999.99"),
            percentage=Decimal("6.00"),
            version=2,
            is_active=True,
            created_by=admin_user.id
        ),
        CommissionRule(
            min_amount=Decimal("5000.00"),
            max_amount=None,
            percentage=Decimal("9.00"),
            version=2,
            is_active=True,
            created_by=admin_user.id
        )
    ]

    db.add_all(rules)
    db.commit()


def create_second_agent(db):
    agent = User(
        full_name="Second Test Agent",
        email="agent2@gmail.com",
        hashed_password=hash_password("Agent123!"),
        role="agent",
        is_active=True
    )

    db.add(agent)
    db.commit()
    db.refresh(agent)

    return agent


def create_converted_lead(
    client,
    admin_headers,
    agent_id,
    label="Commission Customer"
):
    email_label = label.lower().replace(" ", "")

    response = client.post(
        "/leads/",
        headers=admin_headers,
        json={
            "customer_name": label,
            "email": f"{email_label}@example.com",
            "phone": "9876543210",
            "company_name": "Commission Test Company",
            "source": "Website",
            "status": "converted",
            "notes": "Commission testing",
            "assigned_to": agent_id
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


def create_commission_for_agent(
    client,
    admin_headers,
    agent_id,
    label="Commission Customer",
    amount="2500.00"
):
    lead_id = create_converted_lead(
        client,
        admin_headers,
        agent_id,
        label
    )

    deposit_response = client.post(
        "/deposits/",
        headers=admin_headers,
        json={
            "lead_id": lead_id,
            "amount": amount
        }
    )

    assert deposit_response.status_code == 201

    deposit_id = deposit_response.json()["id"]

    commission_response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=admin_headers
    )

    assert commission_response.status_code == 200

    return commission_response.json()


# ==================================================
# LIST COMMISSIONS TESTS
# ==================================================

def test_admin_can_list_all_commissions(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    second_agent = create_second_agent(db)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id,
        "First Agent Customer"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        second_agent.id,
        "Second Agent Customer"
    )

    response = client.get(
        "/commissions/",
        headers=admin_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2

    agent_ids = {
        commission["agent_id"]
        for commission in data
    }

    assert agent_user.id in agent_ids
    assert second_agent.id in agent_ids


def test_agent_can_only_list_own_commissions(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    second_agent = create_second_agent(db)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    agent_headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id,
        "First Agent Customer"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        second_agent.id,
        "Second Agent Customer"
    )

    response = client.get(
        "/commissions/",
        headers=agent_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1

    assert all(
        commission["agent_id"] == agent_user.id
        for commission in data
    )


def test_commission_list_pagination(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id,
        "First Pagination Customer"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id,
        "Second Pagination Customer"
    )

    response = client.get(
        "/commissions/?skip=0&limit=1",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


# ==================================================
# MY COMMISSIONS TESTS
# ==================================================

def test_agent_can_get_my_commissions(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    second_agent = create_second_agent(db)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    agent_headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id,
        "My Commission Customer"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        second_agent.id,
        "Other Agent Customer"
    )

    response = client.get(
        "/commissions/my",
        headers=agent_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["agent_id"] == agent_user.id


def test_my_commissions_returns_empty_list_when_no_commissions(
    client, admin_user, agent_user
):
    agent_headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    response = client.get(
        "/commissions/my",
        headers=agent_headers
    )

    assert response.status_code == 200
    assert response.json() == []


def test_my_commissions_supports_pagination(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    agent_headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id,
        "First My Commission Customer"
    )

    create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id,
        "Second My Commission Customer"
    )

    response = client.get(
        "/commissions/my?skip=0&limit=1",
        headers=agent_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


# ==================================================
# GET SINGLE COMMISSION TESTS
# ==================================================

def test_admin_can_get_specific_commission(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    commission = create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id
    )

    commission_id = commission["id"]

    response = client.get(
        f"/commissions/{commission_id}",
        headers=admin_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == commission_id
    assert data["agent_id"] == agent_user.id

    assert Decimal(
        data["deposit_amount"]
    ) == Decimal("2500.00")

    assert Decimal(
        data["percentage"]
    ) == Decimal("6.00")

    assert Decimal(
        data["commission_amount"]
    ) == Decimal("150.00")


def test_agent_can_get_own_commission(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    agent_headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    commission = create_commission_for_agent(
        client,
        admin_headers,
        agent_user.id
    )

    commission_id = commission["id"]

    response = client.get(
        f"/commissions/{commission_id}",
        headers=agent_headers
    )

    assert response.status_code == 200

    assert response.json()["id"] == commission_id
    assert response.json()["agent_id"] == agent_user.id


def test_agent_cannot_access_another_agents_commission(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    second_agent = create_second_agent(db)

    admin_headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    agent_headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    commission = create_commission_for_agent(
        client,
        admin_headers,
        second_agent.id
    )

    commission_id = commission["id"]

    response = client.get(
        f"/commissions/{commission_id}",
        headers=agent_headers
    )

    assert response.status_code == 403

    assert response.json()["detail"] == (
        "You can only access your own commissions"
    )


def test_nonexistent_commission_returns_404(
    client, admin_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/commissions/99999",
        headers=headers
    )

    assert response.status_code == 404

    assert response.json()["detail"] == (
        "Commission not found"
    )


# ==================================================
# AUTHENTICATION TESTS
# ==================================================

def test_unauthenticated_user_cannot_list_commissions(
    client
):
    response = client.get(
        "/commissions/"
    )

    assert response.status_code == 401


def test_unauthenticated_user_cannot_get_my_commissions(
    client
):
    response = client.get(
        "/commissions/my"
    )

    assert response.status_code == 401


def test_unauthenticated_user_cannot_get_specific_commission(
    client
):
    response = client.get(
        "/commissions/1"
    )

    assert response.status_code == 401
