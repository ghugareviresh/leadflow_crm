
from getpass import getpass

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.user import User
from app.core.security import hash_password


def create_admin():
    db: Session = SessionLocal()

    try:
        print("\n===== LeadFlow CRM - Create Admin =====\n")

        full_name = input("Enter Admin full name: ").strip()
        email = input("Enter Admin email: ").strip().lower()

        password = getpass("Enter Admin password: ")
        confirm_password = getpass("Confirm Admin password: ")

        if not full_name or not email or not password:
            print("Error: All fields are required.")
            return

        if password != confirm_password:
            print("Error: Passwords do not match.")
            return

        if len(password) < 8:
            print("Error: Password must contain at least 8 characters.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("Error: This email is already registered.")
            return

        admin = User(
            full_name=full_name,
            email=email,
            hashed_password=hash_password(password),
            role="admin",
            is_active=True
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdmin account created successfully!")
        print(f"Admin ID: {admin.id}")
        print(f"Admin Name: {admin.full_name}")
        print(f"Admin Email: {admin.email}")
        print(f"Role: {admin.role}")

    except Exception as error:
        db.rollback()
        print(f"\nError creating Admin: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
