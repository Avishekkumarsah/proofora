"""
API Router End-to-End Test with FastAPI TestClient
Tests the HTTP routes directly through ASGI without network socket binding.
"""
import os
import sys
import io
import json
from PIL import Image
import numpy as np

root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(root_dir, "backend"))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_api():
    print("Testing API endpoints via TestClient...")

    # 1. /health
    r = client.get("/health")
    assert r.status_code == 200, f"/health failed: {r.status_code}"
    print(f"[PASS] /health -> {r.json()['status']}")

    # 2. Login
    login_payload = {
        "email": "creator@verity.org",
        "password": "VerityCreatorPass2026!"
    }
    r = client.post("/api/v1/auth/login", json=login_payload)
    assert r.status_code == 200, f"/auth/login failed: {r.status_code}"
    token_data = r.json()
    token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"[PASS] /api/v1/auth/login -> Logged in: {token_data['user']['email']}")

    # 3. /auth/me
    r = client.get("/api/v1/auth/me", headers=headers)
    assert r.status_code == 200
    print(f"[PASS] /api/v1/auth/me -> {r.json()['display_name']}")

    # 4. /dashboard/stats
    r = client.get("/api/v1/dashboard/stats", headers=headers)
    assert r.status_code == 200
    stats = r.json()
    print(f"[PASS] /api/v1/dashboard/stats -> Assets: {stats['overview']['total_registered_assets']}")

    # 5. List Assets
    r = client.get("/api/v1/assets", headers=headers)
    assert r.status_code == 200
    assets = r.json()
    print(f"[PASS] /api/v1/assets -> Found {len(assets)} assets for user")

    # 6. Verify UUID (public endpoint)
    if assets:
        first_uuid = assets[0]["asset_uuid"]
        r = client.get(f"/api/v1/verify/{first_uuid}")
        assert r.status_code == 200
        print(f"[PASS] /api/v1/verify/{first_uuid} -> Verified (Status: {r.json()['registration_status']})")

    # 7. Media Analysis API
    arr = np.random.randint(60, 200, (150, 150, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr, "RGB").save(buf, "PNG")
    test_bytes = buf.getvalue()

    files = {"file": ("api_test.png", test_bytes, "image/png")}
    r = client.post("/api/v1/media/analyze", files=files, headers=headers)
    assert r.status_code in (200, 201), f"/media/analyze failed: {r.status_code}"
    print(f"[PASS] /api/v1/media/analyze -> Verdict: {r.json()['verdict']}")

    # 8. Blockchain Verify Commitment
    bc_payload = {"commitment": "0x" + "1" * 64}
    r = client.post("/api/v1/blockchain/verify-commitment", json=bc_payload)
    assert r.status_code == 200
    print(f"[PASS] /api/v1/blockchain/verify-commitment -> Result: verified={r.json()['verified']}")

    print("\nALL HTTP REST API ROUTE TESTS PASSED SUCCESSFULLY.")

if __name__ == "__main__":
    test_api()

