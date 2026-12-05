
from decimal import Decimal

from app.models.commission import Commission
from app.models.commission_rule import CommissionRule
from app.models.deposit import Deposit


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


def create_converted_lead(
    client,
    admin_headers,
    assigned_to=None,
    customer_name="Deposit Test Customer"
):
    response = client.post(
        "/leads/",
        headers=admin_headers,
        json={
            "customer_name": customer_name,
            "email": f"{customer_name.lower().replace(' ', '')}@example.com",
            "phone": "9876543210",
            "company_name": "Deposit Test Company",
            "source": "Website",
            "status": "converted",
            "notes": "Deposit testing",
            "assigned_to": assigned_to
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


def create_deposit(client, headers, lead_id, amount="2500.00"):
    return client.post(
        "/deposits/",
        headers=headers,
        json={
            "lead_id": lead_id,
            "amount": amount
        }
    )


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

    return rules


# ==================================================
# CREATE DEPOSIT TESTS
# ==================================================

def test_admin_can_create_deposit(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    response = create_deposit(
        client,
        admin_headers,
        lead_id
    )

    assert response.status_code == 201

    data = response.json()

    assert data["lead_id"] == lead_id
    assert Decimal(data["amount"]) == Decimal("2500.00")
    assert data["status"] == "pending"
    assert data["recorded_by"] == admin_user.id
    assert data["confirmed_by"] is None
    assert data["confirmed_at"] is None


def test_agent_can_create_deposit_for_assigned_lead(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    lead_id = create_converted_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    response = create_deposit(
        client,
        agent_headers,
        lead_id
    )

    assert response.status_code == 201
    assert response.json()["recorded_by"] == agent_user.id
    assert response.json()["status"] == "pending"


def test_agent_cannot_create_deposit_for_unassigned_lead(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    lead_id = create_converted_lead(
        client,
        admin_headers
    )

    response = create_deposit(
        client,
        agent_headers,
        lead_id
    )

    assert response.status_code == 403


def test_deposit_requires_converted_lead(
    client, admin_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_response = client.post(
        "/leads/",
        headers=admin_headers,
        json={
            "customer_name": "New Lead",
            "email": "newlead@example.com",
            "phone": "9876543210",
            "company_name": "Test Company",
            "source": "Website",
            "status": "new",
            "notes": "Not converted",
            "assigned_to": None
        }
    )

    assert lead_response.status_code == 201

    lead_id = lead_response.json()["id"]

    response = create_deposit(
        client,
        admin_headers,
        lead_id
    )

    assert response.status_code == 400


def test_deposit_for_nonexistent_lead_returns_404(
    client, admin_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = create_deposit(
        client,
        headers,
        99999
    )

    assert response.status_code == 404


def test_deposit_rejects_zero_amount(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    response = create_deposit(
        client,
        headers,
        lead_id,
        "0"
    )

    assert response.status_code == 422


def test_deposit_rejects_negative_amount(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    response = create_deposit(
        client,
        headers,
        lead_id,
        "-100"
    )

    assert response.status_code == 422


# ==================================================
# LIST DEPOSIT TESTS
# ==================================================

def test_admin_can_list_all_deposits(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    create_deposit(client, headers, lead_id, "1000")
    create_deposit(client, headers, lead_id, "2000")

    response = client.get(
        "/deposits/",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_agent_only_sees_deposits_they_recorded(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    lead_id = create_converted_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    create_deposit(
        client,
        admin_headers,
        lead_id,
        "1000"
    )

    create_deposit(
        client,
        agent_headers,
        lead_id,
        "2000"
    )

    response = client.get(
        "/deposits/",
        headers=agent_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["recorded_by"] == agent_user.id

    assert Decimal(
        response.json()[0]["amount"]
    ) == Decimal("2000.00")


def test_filter_deposits_by_status(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    pending = create_deposit(
        client, headers, lead_id, "1000"
    )

    rejected = create_deposit(
        client, headers, lead_id, "2000"
    )

    assert pending.status_code == 201
    assert rejected.status_code == 201

    rejected_id = rejected.json()["id"]

    reject_response = client.post(
        f"/deposits/{rejected_id}/reject",
        headers=headers
    )

    assert reject_response.status_code == 200

    response = client.get(
        "/deposits/?deposit_status=rejected",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "rejected"


def test_deposit_pagination(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    for amount in ["1000", "2000", "3000"]:
        create_deposit(
            client,
            headers,
            lead_id,
            amount
        )

    response = client.get(
        "/deposits/?skip=0&limit=2",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# ==================================================
# GET SINGLE DEPOSIT TESTS
# ==================================================

def test_admin_can_get_deposit(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id
    )

    deposit_id = created.json()["id"]

    response = client.get(
        f"/deposits/{deposit_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == deposit_id


def test_agent_can_get_own_recorded_deposit(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    lead_id = create_converted_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        agent_headers,
        lead_id
    )

    deposit_id = created.json()["id"]

    response = client.get(
        f"/deposits/{deposit_id}",
        headers=agent_headers
    )

    assert response.status_code == 200
    assert response.json()["recorded_by"] == agent_user.id


def test_agent_cannot_get_deposit_recorded_by_admin(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    lead_id = create_converted_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        admin_headers,
        lead_id
    )

    deposit_id = created.json()["id"]

    response = client.get(
        f"/deposits/{deposit_id}",
        headers=agent_headers
    )

    assert response.status_code == 403


def test_get_nonexistent_deposit_returns_404(
    client, admin_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.get(
        "/deposits/99999",
        headers=headers
    )

    assert response.status_code == 404


# ==================================================
# CONFIRM DEPOSIT AND COMMISSION TESTS
# ==================================================

def test_admin_can_confirm_deposit_and_generate_commission(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id,
        "2500"
    )

    deposit_id = created.json()["id"]

    response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["deposit_id"] == deposit_id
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

    assert data["rule_version"] == 2

    deposit = db.query(Deposit).filter(
        Deposit.id == deposit_id
    ).first()

    assert deposit.status == "confirmed"
    assert deposit.confirmed_by == admin_user.id
    assert deposit.confirmed_at is not None


def test_confirming_deposit_twice_does_not_duplicate_commission(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id,
        "2500"
    )

    deposit_id = created.json()["id"]

    first_response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=headers
    )

    second_response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=headers
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert (
        first_response.json()["id"]
        == second_response.json()["id"]
    )

    commission_count = db.query(Commission).filter(
        Commission.deposit_id == deposit_id
    ).count()

    assert commission_count == 1


def test_commission_calculation_for_small_deposit(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id,
        "500"
    )

    response = client.post(
        f"/deposits/{created.json()['id']}/confirm",
        headers=headers
    )

    assert response.status_code == 200

    assert Decimal(
        response.json()["percentage"]
    ) == Decimal("3.00")

    assert Decimal(
        response.json()["commission_amount"]
    ) == Decimal("15.00")


def test_commission_calculation_for_large_deposit(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id,
        "6000"
    )

    response = client.post(
        f"/deposits/{created.json()['id']}/confirm",
        headers=headers
    )

    assert response.status_code == 200

    assert Decimal(
        response.json()["percentage"]
    ) == Decimal("9.00")

    assert Decimal(
        response.json()["commission_amount"]
    ) == Decimal("540.00")


def test_cannot_confirm_deposit_without_active_rules(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id
    )

    response = client.post(
        f"/deposits/{created.json()['id']}/confirm",
        headers=headers
    )

    assert response.status_code == 400


def test_agent_cannot_confirm_deposit(
    client, admin_user, agent_user
):
    admin_headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    agent_headers = get_auth_headers(
        client, "agent@gmail.com", "Agent123!"
    )

    lead_id = create_converted_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        admin_headers,
        lead_id
    )

    response = client.post(
        f"/deposits/{created.json()['id']}/confirm",
        headers=agent_headers
    )

    assert response.status_code == 403


def test_confirm_nonexistent_deposit_returns_404(
    client, admin_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    response = client.post(
        "/deposits/99999/confirm",
        headers=headers
    )

    assert response.status_code == 404


def test_cannot_confirm_deposit_for_unassigned_lead(
    client, admin_user, db
):
    add_active_commission_rules(db, admin_user)

    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=None
    )

    created = create_deposit(
        client,
        headers,
        lead_id
    )

    assert created.status_code == 201

    deposit_id = created.json()["id"]

    response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=headers
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "The lead must be assigned to an agent before confirmation."
    )


# ==================================================
# REJECT DEPOSIT TESTS
# ==================================================

def test_admin_can_reject_pending_deposit(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client, "admin@gmail.com", "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id
    )

    deposit_id = created.json()["id"]

    response = client.post(
        f"/deposits/{deposit_id}/reject",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"


def test_rejected_deposit_cannot_be_confirmed(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id
    )

    deposit_id = created.json()["id"]

    reject_response = client.post(
        f"/deposits/{deposit_id}/reject",
        headers=headers
    )

    assert reject_response.status_code == 200

    response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=headers
    )

    assert response.status_code == 400

    commission_count = db.query(Commission).filter(
        Commission.deposit_id == deposit_id
    ).count()

    assert commission_count == 0


def test_agent_cannot_reject_deposit(
    client, admin_user, agent_user
):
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

    lead_id = create_converted_lead(
        client,
        admin_headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        admin_headers,
        lead_id
    )

    response = client.post(
        f"/deposits/{created.json()['id']}/reject",
        headers=agent_headers
    )

    assert response.status_code == 403


def test_reject_nonexistent_deposit_returns_404(
    client, admin_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.post(
        "/deposits/99999/reject",
        headers=headers
    )

    assert response.status_code == 404


def test_cannot_reject_already_confirmed_deposit(
    client, admin_user, agent_user, db
):
    add_active_commission_rules(db, admin_user)

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    lead_id = create_converted_lead(
        client,
        headers,
        assigned_to=agent_user.id
    )

    created = create_deposit(
        client,
        headers,
        lead_id
    )

    deposit_id = created.json()["id"]

    confirm_response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=headers
    )

    assert confirm_response.status_code == 200

    response = client.post(
        f"/deposits/{deposit_id}/reject",
        headers=headers
    )

    assert response.status_code == 400


# ==================================================
# AUTHENTICATION TESTS
# ==================================================

def test_unauthenticated_user_cannot_list_deposits(client):
    response = client.get("/deposits/")

    assert response.status_code == 401


def test_unauthenticated_user_cannot_create_deposit(client):
    response = client.post(
        "/deposits/",
        json={
            "lead_id": 1,
            "amount": "1000"
        }
    )

    assert response.status_code == 401
