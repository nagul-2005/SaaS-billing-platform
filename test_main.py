import pytest
from fastapi.testclient import TestClient
from database import SessionLocal, Base, engine
from main import app
from seed import seed_database

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    # Seed fresh data before tests run
    seed_database()
    yield

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_get_users():
    response = client.get("/users")
    assert response.status_code == 200
    users = response.json()
    assert len(users) >= 5

def test_get_plans():
    response = client.get("/plans")
    assert response.status_code == 200
    plans = response.json()
    assert len(plans) == 3

def test_log_usage_success():
    # User 1 (Alice) is active with active subscription
    response = client.post("/usage", json={"user_id": 1, "units_consumed": 50})
    assert response.status_code == 201
    data = response.json()
    assert data["units_consumed"] == 50
    assert "id" in data

def test_log_usage_suspended_user():
    # User 3 (Charlie) is suspended -> must be rejected with 400
    response = client.post("/usage", json={"user_id": 3, "units_consumed": 25})
    assert response.status_code == 400
    assert "suspended" in response.json()["detail"].lower()

def test_log_usage_canceled_subscription():
    # User 5 (Eve) has canceled subscription -> must be rejected with 400
    response = client.post("/usage", json={"user_id": 5, "units_consumed": 30})
    assert response.status_code == 400
    assert "canceled" in response.json()["detail"].lower() or "no active subscription" in response.json()["detail"].lower()

def test_log_usage_nonexistent_user():
    # User 9999 does not exist -> 404
    response = client.post("/usage", json={"user_id": 9999, "units_consumed": 10})
    assert response.status_code == 404

def test_log_usage_invalid_pydantic_validation():
    # Invalid units_consumed (<= 0) -> 422
    response = client.post("/usage", json={"user_id": 1, "units_consumed": 0})
    assert response.status_code == 422

def test_calculate_current_month_bill():
    # User 1 (Alice) on Pro Plan ($30.00 base, 2500 quota, $0.03 overage)
    response = client.get("/billing/1/current-month")
    assert response.status_code == 200
    bill = response.json()
    assert bill["user_id"] == 1
    assert bill["plan_name"] == "Pro"
    assert bill["base_price_cents"] == 3000
    assert bill["monthly_quota"] == 2500
    assert bill["overage_rate_cents"] == 3
    assert "total_bill_formatted" in bill
    assert bill["total_bill_formatted"].startswith("$")
    assert bill["total_cents"] >= 3000

def test_single_active_subscription_rule():
    # Subscribe User 2 (Bob) to Enterprise Plan (id=3)
    response = client.post("/subscriptions", json={"user_id": 2, "plan_id": 3})
    assert response.status_code == 201
    sub = response.json()
    assert sub["plan_id"] == 3
    assert sub["status"] == "active"

    # Verify active subscription endpoint returns Enterprise plan for user 2
    sub_detail = client.get("/subscriptions/user/2")
    assert sub_detail.status_code == 200
    assert sub_detail.json()["plan"]["name"] == "Enterprise"
