
from decimal import Decimal

from app.db.database import SessionLocal
from app.models.user import User
from app.models.commission_rule import CommissionRule


def seed_commission_rules():
    db = SessionLocal()

    try:
        existing_count = db.query(CommissionRule).count()

        if existing_count > 0:
            print(
                f"Commission rules already exist ({existing_count})."
            )
            print("No new rules were inserted.")
            return

        admin = (
            db.query(User)
            .filter(
                User.role == "admin",
                User.is_active.is_(True)
            )
            .order_by(User.id)
            .first()
        )

        if admin is None:
            print("No active Admin account found.")
            print("Create an Admin account first.")
            return

        rules = [
            CommissionRule(
                min_amount=Decimal("0.00"),
                max_amount=Decimal("999.99"),
                percentage=Decimal("2.00"),
                version=1,
                is_active=True,
                created_by=admin.id
            ),
            CommissionRule(
                min_amount=Decimal("1000.00"),
                max_amount=Decimal("4999.99"),
                percentage=Decimal("5.00"),
                version=1,
                is_active=True,
                created_by=admin.id
            ),
            CommissionRule(
                min_amount=Decimal("5000.00"),
                max_amount=None,
                percentage=Decimal("8.00"),
                version=1,
                is_active=True,
                created_by=admin.id
            )
        ]

        db.add_all(rules)
        db.commit()

        print("Default commission rules created successfully!")
        print("")

        for rule in rules:
            upper = (
                str(rule.max_amount)
                if rule.max_amount is not None
                else "Unlimited"
            )

            print(
                f"Rule ID: {rule.id} | "
                f"${rule.min_amount} - ${upper} | "
                f"{rule.percentage}% | "
                f"Version: {rule.version}"
            )

    except Exception as error:
        db.rollback()
        print("Unable to create commission rules.")
        print("Error:", error)

    finally:
        db.close()


if __name__ == "__main__":
    seed_commission_rules()
