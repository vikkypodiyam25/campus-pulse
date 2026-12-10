
import getpass

from app.db.database import SessionLocal
from app.models.user import User
from app.core.security import hash_password
from app.core.constants import Role


def create_admin():
    db = SessionLocal()

    try:
        print("\n===== Campus Pulse Admin Setup =====")

        name = input("Enter admin name: ").strip()
        email = input("Enter admin email: ").strip().lower()
        password = getpass.getpass("Enter admin password: ")
        confirm_password = getpass.getpass("Confirm password: ")

        if not name or not email:
            print("Name and email are required.")
            return

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("This email is already registered.")
            return

        admin = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role=Role.ORG_ADMIN,
            is_active=True
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdmin account created successfully!")
        print("Admin ID:", admin.id)
        print("Admin Role:", admin.role)

    except Exception:
        db.rollback()
        print("Admin creation failed. Check your database configuration.")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
