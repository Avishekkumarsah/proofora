"""
API Router End-to-End Test with FastAPI TestClient
"""
import io
import os
import sys
import uuid
import numpy as np
from PIL import Image
from fastapi.testclient import TestClient

root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(root_dir, "backend"))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_api():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["blockchain_enabled"] is True

    email = f"smoke_{uuid.uuid4().hex[:8]}@verity.org"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword!123", "display_name": "Smoke User"},
    )
    assert r.status_code == 201
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    arr = np.random.randint(50, 210, (160, 160, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr, "RGB").save(buf, "PNG")
    img_bytes = buf.getvalue()

    reg = client.post(
        "/api/v1/assets/register",
        files={"file": ("smoke_work.png", img_bytes, "image/png")},
        headers=headers,
    )
    assert reg.status_code == 201
    asset_uuid = reg.json()["asset"]["asset_uuid"]
    asset_id = reg.json()["asset"]["id"]

    anc = client.post("/api/v1/blockchain/anchor", json={"asset_id": asset_id}, headers=headers)
    assert anc.status_code == 201

    pub = client.get(f"/api/v1/verify/{asset_uuid}")
    assert pub.status_code == 200
    assert pub.json()["claims"][0]["signature_status"] == "VALID"

    reuse = client.post("/api/v1/matches/check-reuse", files={"file": ("copy.png", img_bytes, "image/png")}, headers=headers)
    assert reuse.status_code == 200
    assert reuse.json()["is_exact_match"] is True
    print("ALL API SMOKE TESTS PASSED.")


if __name__ == "__main__":
    test_api()
