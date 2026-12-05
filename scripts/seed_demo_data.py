"""
VERITY - Demo Seed Script
Populates the database with sample users, registered assets, Ed25519 claims, and blockchain commitments.
"""
import io
import os
import sys
import numpy as np
from PIL import Image
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.blockchain.service import blockchain_service
from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.schemas.user import UserRegister
from app.services.asset_service import register_new_asset
from app.services.auth_service import register_user


def seed():
    print("Initializing VERITY database schema...")
    init_db()
    db = SessionLocal()

    accounts = [
        {"email": "admin@verity.org", "password": "VerityAdminPass2026!", "display_name": "VERITY Administrator", "role": "admin"},
        {"email": "researcher@verity.org", "password": "VerityResearchPass2026!", "display_name": "Dr. Elena Rostova", "role": "researcher"},
        {"email": "creator@verity.org", "password": "VerityCreatorPass2026!", "display_name": "Marcus Sterling", "role": "user"},
    ]

    users = {}
    for acc in accounts:
        u = db.query(User).filter(User.email == acc["email"]).first()
        if not u:
            u = register_user(db, UserRegister(email=acc["email"], password=acc["password"], display_name=acc["display_name"]))
            u.role = acc["role"]
            db.commit()
            db.refresh(u)
        users[acc["email"]] = u

    creator = users["creator@verity.org"]
    researcher = users["researcher@verity.org"]

    arr = np.random.randint(60, 220, (300, 300, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr, "RGB").save(buf, "PNG")
    photo_asset, _ = register_new_asset(
        db=db,
        user=creator,
        filename="highlands_landscape_raw.png",
        file_bytes=buf.getvalue(),
        claim_type="original_creator",
        claim_statement="Original landscape photograph captured in Scottish Highlands.",
    )
    photo_bc = blockchain_service.anchor_version(db, photo_asset.id)
    print(f"Registered & anchored photo: {photo_asset.asset_uuid} (Block #{photo_bc.block_number})")

    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(72, 720, "VERITY Provenance & Digital Authorship Technical Whitepaper")
    c.setFont("Helvetica", 10)
    c.drawString(72, 695, "Hybrid AI detection, perceptual hashing, Ed25519 receipts, and EVM Merkle commitments.")
    c.save()
    doc_asset, _ = register_new_asset(
        db=db,
        user=researcher,
        filename="verity_whitepaper.pdf",
        file_bytes=pdf_buf.getvalue(),
        claim_type="original_creator",
        claim_statement="Original technical manuscript registered for provenance protection.",
    )
    doc_bc = blockchain_service.anchor_version(db, doc_asset.id)
    print(f"Registered & anchored document: {doc_asset.asset_uuid} (Block #{doc_bc.block_number})")
    db.close()


if __name__ == "__main__":
    seed()
