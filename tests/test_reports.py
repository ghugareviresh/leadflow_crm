
from decimal import Decimal

from app.models.commission_rule import CommissionRule
from app.models.user import User
from app.core.security import hash_password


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


def create_lead(
    client,
    headers,
    customer_name,
    status,
    assigned_to=None
):
    response = client.post(
        "/leads/",
        headers=headers,
        json={
            "customer_name": customer_name,
            "email": f"{customer_name.lower().replace(' ', '')}@example.com",
            "phone": "9876543210",
            "company_name": "Report Test Company",
            "source": "Website",
            "status": status,
            "notes": "Report testing",
            "assigned_to": assigned_to
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


def create_deposit(
    client,
    headers,
    lead_id,
    amount="2500.00"
):
    response = client.post(
        "/deposits/",
        headers=headers,
        json={
            "lead_id": lead_id,
            "amount": amount
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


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


def create_confirmed_deposit(
    client,
    admin_headers,
    lead_id,
    amount="2500.00"
):
    deposit_id = create_deposit(
        client,
        admin_headers,
        lead_id,
        amount
    )

    response = client.post(
        f"/deposits/{deposit_id}/confirm",
        headers=admin_headers
    )

    assert response.status_code == 200

    return deposit_id


# ==================================================
# ADMIN DASHBOARD TESTS
# ==================================================

def test_admin_can_view_dashboard_summary(
    client, admin_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/reports/dashboard",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_leads"] == 0
    assert data["new_leads"] == 0
    assert data["contacted_leads"] == 0
    assert data["qualified_leads"] == 0
    assert data["converted_leads"] == 0
    assert data["lost_leads"] == 0

    assert data["total_deposits"] == 0
    assert data["pending_deposits"] == 0
    assert data["confirmed_deposits"] == 0
    assert data["rejected_deposits"] == 0

    assert Decimal(
        data["confirmed_deposit_amount"]
    ) == Decimal("0")

    assert Decimal(
        data["total_commission"]
    ) == Decimal("0")


def test_admin_dashboard_counts_all_lead_statuses(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    create_lead(
        client, headers, "New Customer", "new"
    )

    create_lead(
        client, headers, "Contacted Customer", "contacted"
    )

    create_lead(
        client, headers, "Qualified Customer", "qualified"
    )

    create_lead(
        client,
        headers,
        "Converted Customer",
        "converted",
        assigned_to=agent_user.id
    )

    create_lead(
        client, headers, "Lost Customer", "lost"
    )

    response = client.get(
        "/reports/dashboard",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_leads"] == 5
    assert data["new_leads"] == 1
    assert data["contacted_leads"] == 1
    assert data["qualified_leads"] == 1
    assert data["converted_leads"] == 1
    assert data["lost_leads"] == 1


# ==================================================
# AGENT DASHBOARD TESTS
# ==================================================

def test_agent_can_view_own_dashboard(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    response = client.get(
        "/reports/dashboard",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_leads"] == 0
    assert data["total_deposits"] == 0
    assert Decimal(data["total_commission"]) == Decimal("0")


def test_agent_dashboard_shows_only_assigned_leads(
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

    create_lead(
        client,
        admin_headers,
        "Assigned New Customer",
        "new",
        assigned_to=agent_user.id
    )

    create_lead(
        client,
        admin_headers,
        "Assigned Converted Customer",
        "converted",
        assigned_to=agent_user.id
    )

    create_lead(
        client,
        admin_headers,
        "Other Customer",
        "new"
    )

    response = client.get(
        "/reports/dashboard",
        headers=agent_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_leads"] == 2
    assert data["new_leads"] == 1
    assert data["converted_leads"] == 1


def test_agent_dashboard_counts_only_own_recorded_deposits(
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

    lead_id = create_lead(
        client,
        admin_headers,
        "Deposit Visibility Customer",
        "converted",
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
        "/reports/dashboard",
        headers=agent_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_deposits"] == 1
    assert data["pending_deposits"] == 1


# ==================================================
# LEAD STATUS REPORT TESTS
# ==================================================

def test_admin_can_view_lead_status_report(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    create_lead(
        client, headers, "Customer One", "new"
    )

    create_lead(
        client, headers, "Customer Two", "contacted"
    )

    create_lead(
        client,
        headers,
        "Customer Three",
        "converted",
        assigned_to=agent_user.id
    )

    response = client.get(
        "/reports/lead-status",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["new"] == 1
    assert data["contacted"] == 1
    assert data["qualified"] == 0
    assert data["converted"] == 1
    assert data["lost"] == 0
    assert data["total"] == 3


def test_agent_lead_status_report_shows_only_assigned_leads(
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

    create_lead(
        client,
        admin_headers,
        "Assigned New",
        "new",
        assigned_to=agent_user.id
    )

    create_lead(
        client,
        admin_headers,
        "Assigned Qualified",
        "qualified",
        assigned_to=agent_user.id
    )

    create_lead(
        client,
        admin_headers,
        "Unassigned New",
        "new"
    )

    response = client.get(
        "/reports/lead-status",
        headers=agent_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["new"] == 1
    assert data["qualified"] == 1
    assert data["total"] == 2


def test_empty_lead_status_report(
    client, admin_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/reports/lead-status",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data == {
        "new": 0,
        "contacted": 0,
        "qualified": 0,
        "converted": 0,
        "lost": 0,
        "total": 0
    }


# ==================================================
# AGENT PERFORMANCE REPORT TESTS
# ==================================================

def test_admin_can_view_agent_performance(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        f"/reports/agents/{agent_user.id}",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["agent_id"] == agent_user.id
    assert data["agent_name"] == "Test Agent"

    assert data["leads_assigned"] == 0
    assert data["converted_leads"] == 0
    assert data["confirmed_deposits"] == 0

    assert Decimal(
        data["confirmed_deposit_amount"]
    ) == Decimal("0")

    assert Decimal(
        data["total_commission"]
    ) == Decimal("0")


def test_agent_can_view_own_performance(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    response = client.get(
        f"/reports/agents/{agent_user.id}",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["agent_id"] == agent_user.id
    assert data["agent_name"] == "Test Agent"


def test_agent_cannot_view_other_agent_performance(
    client, admin_user, agent_user, db
):
    other_agent = User(
        full_name="Other Agent",
        email="otheragent@gmail.com",
        hashed_password=hash_password("OtherAgent123!"),
        role="agent",
        is_active=True
    )

    db.add(other_agent)
    db.commit()
    db.refresh(other_agent)

    headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    response = client.get(
        f"/reports/agents/{other_agent.id}",
        headers=headers
    )

    assert response.status_code == 403


def test_admin_gets_404_for_nonexistent_agent(
    client, admin_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/reports/agents/99999",
        headers=headers
    )

    assert response.status_code == 404


def test_admin_cannot_view_performance_of_non_agent_user(
    client, admin_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        f"/reports/agents/{admin_user.id}",
        headers=headers
    )

    assert response.status_code == 404


# ==================================================
# AUTHENTICATION TESTS
# ==================================================

def test_unauthenticated_user_cannot_view_dashboard(
    client
):
    response = client.get(
        "/reports/dashboard"
    )

    assert response.status_code == 401


def test_unauthenticated_user_cannot_view_lead_status(
    client
):
    response = client.get(
        "/reports/lead-status"
    )

    assert response.status_code == 401


def test_unauthenticated_user_cannot_view_agent_performance(
    client, agent_user
):
    response = client.get(
        f"/reports/agents/{agent_user.id}"
    )

    assert response.status_code == 401
