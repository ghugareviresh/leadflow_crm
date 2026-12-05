
from decimal import Decimal

import pytest

from app.models.commission_rule import CommissionRule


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


def add_commission_rule(
    db,
    admin_user,
    min_amount,
    max_amount,
    percentage,
    version=1,
    is_active=True
):
    rule = CommissionRule(
        min_amount=Decimal(str(min_amount)),
        max_amount=(
            Decimal(str(max_amount))
            if max_amount is not None
            else None
        ),
        percentage=Decimal(str(percentage)),
        version=version,
        is_active=is_active,
        created_by=admin_user.id
    )

    db.add(rule)
    db.commit()
    db.refresh(rule)

    return rule


def add_rule_set(
    db,
    admin_user,
    version=1,
    is_active=True
):
    rules = [
        CommissionRule(
            min_amount=Decimal("0.00"),
            max_amount=Decimal("999.99"),
            percentage=Decimal("2.00"),
            version=version,
            is_active=is_active,
            created_by=admin_user.id
        ),
        CommissionRule(
            min_amount=Decimal("1000.00"),
            max_amount=Decimal("4999.99"),
            percentage=Decimal("5.00"),
            version=version,
            is_active=is_active,
            created_by=admin_user.id
        ),
        CommissionRule(
            min_amount=Decimal("5000.00"),
            max_amount=None,
            percentage=Decimal("8.00"),
            version=version,
            is_active=is_active,
            created_by=admin_user.id
        )
    ]

    db.add_all(rules)
    db.commit()

    return rules


def valid_rule_payload():
    return {
        "rules": [
            {
                "min_amount": "0.00",
                "max_amount": "999.99",
                "percentage": "3.00"
            },
            {
                "min_amount": "1000.00",
                "max_amount": "4999.99",
                "percentage": "6.00"
            },
            {
                "min_amount": "5000.00",
                "max_amount": None,
                "percentage": "9.00"
            }
        ]
    }


# ==================================================
# LIST ALL COMMISSION RULES
# ==================================================

def test_admin_can_list_all_commission_rules(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=True
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/commission-rules/",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 3

    assert all(
        rule["version"] == 1
        for rule in data
    )


def test_admin_can_view_historical_commission_rules(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=False
    )

    add_rule_set(
        db,
        admin_user,
        version=2,
        is_active=True
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/commission-rules/",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 6

    versions = [
        rule["version"]
        for rule in data
    ]

    assert versions == [2, 2, 2, 1, 1, 1]


def test_commission_rules_are_ordered_by_version_and_amount(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=False
    )

    add_rule_set(
        db,
        admin_user,
        version=2,
        is_active=True
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/commission-rules/",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data[0]["version"] == 2
    assert data[1]["version"] == 2
    assert data[2]["version"] == 2

    assert Decimal(
        data[0]["min_amount"]
    ) == Decimal("0.00")

    assert Decimal(
        data[1]["min_amount"]
    ) == Decimal("1000.00")

    assert Decimal(
        data[2]["min_amount"]
    ) == Decimal("5000.00")


# ==================================================
# LIST ACTIVE COMMISSION RULES
# ==================================================

def test_admin_can_list_active_commission_rules(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=False
    )

    add_rule_set(
        db,
        admin_user,
        version=2,
        is_active=True
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/commission-rules/active",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 3

    assert all(
        rule["is_active"] is True
        for rule in data
    )

    assert all(
        rule["version"] == 2
        for rule in data
    )


def test_active_rules_return_empty_list_when_none_exist(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=False
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.get(
        "/commission-rules/active",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json() == []


# ==================================================
# PUBLISH COMMISSION RULES
# ==================================================

def test_admin_can_publish_new_commission_rules(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=True
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.post(
        "/commission-rules/",
        headers=headers,
        json=valid_rule_payload()
    )

    assert response.status_code == 201

    data = response.json()

    assert len(data) == 3

    assert all(
        rule["version"] == 2
        for rule in data
    )

    assert all(
        rule["is_active"] is True
        for rule in data
    )

    assert all(
        rule["created_by"] == admin_user.id
        for rule in data
    )


def test_publishing_new_rules_deactivates_previous_rules(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=True
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.post(
        "/commission-rules/",
        headers=headers,
        json=valid_rule_payload()
    )

    assert response.status_code == 201

    old_rules = db.query(CommissionRule).filter(
        CommissionRule.version == 1
    ).all()

    new_rules = db.query(CommissionRule).filter(
        CommissionRule.version == 2
    ).all()

    assert len(old_rules) == 3
    assert len(new_rules) == 3

    assert all(
        rule.is_active is False
        for rule in old_rules
    )

    assert all(
        rule.is_active is True
        for rule in new_rules
    )


def test_publishing_rules_increments_version_correctly(
    client, admin_user, db
):
    add_rule_set(
        db,
        admin_user,
        version=1,
        is_active=False
    )

    add_rule_set(
        db,
        admin_user,
        version=3,
        is_active=False
    )

    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.post(
        "/commission-rules/",
        headers=headers,
        json=valid_rule_payload()
    )

    assert response.status_code == 201

    data = response.json()

    assert all(
        rule["version"] == 4
        for rule in data
    )


def test_publishing_rules_without_existing_history_starts_at_version_one(
    client, admin_user
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.post(
        "/commission-rules/",
        headers=headers,
        json=valid_rule_payload()
    )

    assert response.status_code == 201

    data = response.json()

    assert len(data) == 3

    assert all(
        rule["version"] == 1
        for rule in data
    )


# ==================================================
# COMMISSION RULE VALIDATION TESTS
# ==================================================

@pytest.mark.parametrize(
    "rules",
    [
        # First slab does not start at zero.
        [
            {
                "min_amount": "100.00",
                "max_amount": "999.99",
                "percentage": "3.00"
            },
            {
                "min_amount": "1000.00",
                "max_amount": None,
                "percentage": "6.00"
            }
        ],

        # Gap between slabs.
        [
            {
                "min_amount": "0.00",
                "max_amount": "999.99",
                "percentage": "3.00"
            },
            {
                "min_amount": "1001.00",
                "max_amount": None,
                "percentage": "6.00"
            }
        ],

        # Overlap between slabs.
        [
            {
                "min_amount": "0.00",
                "max_amount": "1000.00",
                "percentage": "3.00"
            },
            {
                "min_amount": "1000.00",
                "max_amount": None,
                "percentage": "6.00"
            }
        ],

        # Last slab has a maximum.
        [
            {
                "min_amount": "0.00",
                "max_amount": "999.99",
                "percentage": "3.00"
            },
            {
                "min_amount": "1000.00",
                "max_amount": "4999.99",
                "percentage": "6.00"
            }
        ],

        # Intermediate slab has unlimited maximum.
        [
            {
                "min_amount": "0.00",
                "max_amount": None,
                "percentage": "3.00"
            },
            {
                "min_amount": "1000.00",
                "max_amount": None,
                "percentage": "6.00"
            }
        ],

        # Percentage exceeds 100.
        [
            {
                "min_amount": "0.00",
                "max_amount": "999.99",
                "percentage": "105.00"
            },
            {
                "min_amount": "1000.00",
                "max_amount": None,
                "percentage": "6.00"
            }
        ],

        # Negative percentage.
        [
            {
                "min_amount": "0.00",
                "max_amount": "999.99",
                "percentage": "-2.00"
            },
            {
                "min_amount": "1000.00",
                "max_amount": None,
                "percentage": "6.00"
            }
        ],

        # Empty rule set.
        []
    ]
)
def test_invalid_commission_rule_sets_are_rejected(
    client, admin_user, rules
):
    headers = get_auth_headers(
        client,
        "admin@gmail.com",
        "admin123"
    )

    response = client.post(
        "/commission-rules/",
        headers=headers,
        json={
            "rules": rules
        }
    )

    assert response.status_code == 422


# ==================================================
# ROLE PERMISSION TESTS
# ==================================================

def test_agent_cannot_list_commission_rules(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    response = client.get(
        "/commission-rules/",
        headers=headers
    )

    assert response.status_code == 403


def test_agent_cannot_list_active_commission_rules(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    response = client.get(
        "/commission-rules/active",
        headers=headers
    )

    assert response.status_code == 403


def test_agent_cannot_publish_commission_rules(
    client, admin_user, agent_user
):
    headers = get_auth_headers(
        client,
        "agent@gmail.com",
        "Agent123!"
    )

    response = client.post(
        "/commission-rules/",
        headers=headers,
        json=valid_rule_payload()
    )

    assert response.status_code == 403


# ==================================================
# AUTHENTICATION TESTS
# ==================================================

def test_unauthenticated_user_cannot_list_commission_rules(
    client
):
    response = client.get(
        "/commission-rules/"
    )

    assert response.status_code == 401


def test_unauthenticated_user_cannot_publish_commission_rules(
    client
):
    response = client.post(
        "/commission-rules/",
        json=valid_rule_payload()
    )

    assert response.status_code == 401
