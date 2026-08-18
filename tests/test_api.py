"""
MH-011 Aegis AI - FastAPI REST Endpoints & Database Integration Unit Tests
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture(scope="module")
def client():
    """Module-scoped TestClient fixture to initialize CUDA PyTorch engines once."""
    with TestClient(app) as c:
        yield c


def test_api_health_check(client):
    """Tests /api/health endpoint returns 200 OK and system status."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ONLINE"
    assert "detector_engine" in data


def test_api_auth_login(client):
    """Tests /api/auth/token endpoint for valid and invalid credentials."""
    # Valid Master Login
    res_valid = client.post("/api/auth/token", data={"username": "admin", "password": "admin123"})
    assert res_valid.status_code == 200
    data = res_valid.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

    # Invalid Credentials Login
    res_invalid = client.post("/api/auth/token", data={"username": "admin", "password": "wrongpassword"})
    assert res_invalid.status_code == 401


def test_camera_crud_endpoints(client):
    """Tests camera REST CRUD workflow: GET, POST, PUT, DELETE /api/config/cameras."""
    # 1. List Cameras
    res_list = client.get("/api/config/cameras")
    assert res_list.status_code == 200
    initial_cams = res_list.json()
    assert isinstance(initial_cams, list)

    # 2. Add New Camera Node
    new_cam_payload = {
        "name": "Cámara Test Norte",
        "location": "Acceso Norte C4",
        "rtsp_url": "http://127.0.0.1:8000/test_feed",
        "is_active": True
    }
    res_create = client.post("/api/config/cameras", json=new_cam_payload)
    assert res_create.status_code == 200
    created_cam = res_create.json()
    assert created_cam["name"] == "Cámara Test Norte"
    cam_id = created_cam["id"]

    # 3. Update Camera Node (PUT)
    update_payload = {
        "name": "Cámara Test Norte Modificada",
        "location": "Acceso Norte C4 Sector 2",
        "rtsp_url": "http://127.0.0.1:8000/test_feed",
        "is_active": True
    }
    res_update = client.put(f"/api/config/cameras/{cam_id}", json=update_payload)
    assert res_update.status_code == 200
    assert res_update.json()["status"] == "success"

    # 4. Delete Camera Node (DELETE)
    res_delete = client.delete(f"/api/config/cameras/{cam_id}")
    assert res_delete.status_code == 200
    assert res_delete.json()["status"] == "success"


def test_thresholds_endpoints(client):
    """Tests live AI threshold tuning endpoints: GET and POST /api/config/thresholds."""
    # Read thresholds
    res_get = client.get("/api/config/thresholds")
    assert res_get.status_code == 200
    data_get = res_get.json()
    assert "conf_threshold" in data_get
    assert "alert_threshold" in data_get

    # Update thresholds live
    update_payload = {
        "conf_threshold": 0.35,
        "alert_threshold": 0.65
    }
    res_post = client.post("/api/config/thresholds", json=update_payload)
    assert res_post.status_code == 200
    assert res_post.json()["status"] == "success"


def test_roi_config_endpoint(client):
    """Tests updating restricted zone (RoI) polygons via POST /api/config/roi."""
    roi_payload = {
        "roi_polygons": [
            [[0.1, 0.1], [0.5, 0.1], [0.5, 0.5], [0.1, 0.5]]
        ]
    }
    res = client.post("/api/config/roi", json=roi_payload)
    assert res.status_code == 200
    assert res.json()["status"] == "success"


def test_evidence_and_report_endpoints(client):
    """Tests /api/evidence listing and CSV report export /api/reports/export."""
    # List evidence clips
    res_ev = client.get("/api/evidence")
    assert res_ev.status_code == 200
    assert isinstance(res_ev.json(), list)

    # Download CSV Audit Report
    res_report = client.get("/api/reports/export")
    assert res_report.status_code == 200
    assert "text/csv" in res_report.headers["content-type"]
    assert "TIMESTAMP_UTC" in res_report.text
