
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.database import Base, get_db
from app.main import app
from app import models

from app.models.user import User
from app.core.security import hash_password


# Test database configuration
TEST_DATABASE_URL = settings.TEST_DATABASE_URL

if "leadflow_test_db" not in TEST_DATABASE_URL:
    raise RuntimeError(
        "Tests must use the leadflow_test_db database."
    )


engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True
)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# Create and remove test database tables
@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)


# Database session for each test
@pytest.fixture()
def db():
    connection = engine.connect()
    transaction = connection.begin()

    session = TestingSessionLocal(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


# Override FastAPI database dependency
@pytest.fixture()
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Admin test account
@pytest.fixture()
def admin_user(db):
    user = User(
        full_name="Test Admin",
        email="admin@gmail.com",
        hashed_password=hash_password("admin123"),
        role="admin",
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


# Agent test account
@pytest.fixture()
def agent_user(db):
    user = User(
        full_name="Test Agent",
        email="agent@gmail.com",
        hashed_password=hash_password("Agent123!"),
        role="agent",
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user
