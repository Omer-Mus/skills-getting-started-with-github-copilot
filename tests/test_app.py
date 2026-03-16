import copy
import pytest
from fastapi.testclient import TestClient

import src.app as app_module
from src.app import app

# Snapshot of a minimal, stable activity set used to reset state before each test
_INITIAL_ACTIVITIES = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"],
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in local leagues",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": [],
    },
}


@pytest.fixture(autouse=True)
def reset_activities():
    """Restore the in-memory activities dict to a known state before every test."""
    app_module.activities.clear()
    app_module.activities.update(copy.deepcopy(_INITIAL_ACTIVITIES))
    yield


@pytest.fixture
def client():
    return TestClient(app, follow_redirects=False)


# ---------------------------------------------------------------------------
# GET /
# ---------------------------------------------------------------------------

def test_root_redirects(client):
    response = client.get("/")
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


# ---------------------------------------------------------------------------
# GET /activities
# ---------------------------------------------------------------------------

def test_get_activities_returns_all(client):
    response = client.get("/activities")
    assert response.status_code == 200
    data = response.json()
    assert "Chess Club" in data
    assert "Soccer Team" in data


def test_get_activities_includes_expected_fields(client):
    response = client.get("/activities")
    chess = response.json()["Chess Club"]
    assert "description" in chess
    assert "schedule" in chess
    assert "max_participants" in chess
    assert "participants" in chess


# ---------------------------------------------------------------------------
# POST /activities/{activity_name}/signup
# ---------------------------------------------------------------------------

def test_signup_success(client):
    response = client.post(
        "/activities/Soccer Team/signup",
        params={"email": "alice@mergington.edu"},
    )
    assert response.status_code == 200
    assert "alice@mergington.edu" in response.json()["message"]
    assert "alice@mergington.edu" in app_module.activities["Soccer Team"]["participants"]


def test_signup_unknown_activity(client):
    response = client.post(
        "/activities/Unknown Activity/signup",
        params={"email": "alice@mergington.edu"},
    )
    assert response.status_code == 404
    assert "Activity not found" in response.json()["detail"]


def test_signup_duplicate_raises_400(client):
    # michael is already in Chess Club from the initial state
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "michael@mergington.edu"},
    )
    assert response.status_code == 400
    assert "already signed up" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# DELETE /activities/{activity_name}/signup
# ---------------------------------------------------------------------------

def test_unregister_success(client):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "michael@mergington.edu"},
    )
    assert response.status_code == 200
    assert "michael@mergington.edu" not in app_module.activities["Chess Club"]["participants"]


def test_unregister_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown Activity/signup",
        params={"email": "michael@mergington.edu"},
    )
    assert response.status_code == 404
    assert "Activity not found" in response.json()["detail"]


def test_unregister_student_not_registered(client):
    response = client.delete(
        "/activities/Soccer Team/signup",
        params={"email": "nobody@mergington.edu"},
    )
    assert response.status_code == 404
    assert "not signed up" in response.json()["detail"].lower()
