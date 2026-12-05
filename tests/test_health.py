
def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "Welcome to LeadFlow CRM"
    assert response.json()["status"] == "running"


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_database_health_endpoint(client):
    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.json()["status"] == "connected"
    assert response.json()["database"] == "leadflow_test_db"
