"""
VERITY - Demo Seed Script
Populates the database with realistic sample users, registered assets,
watermarked copies, blockchain commitments, and reuse alerts.
"""
import io
import os
import sys
import numpy as np
from PIL import Image
from reportlab.pdfgen import canvas

# Ensure backend package is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.models.monitoring import MonitoringSource, DiscoveryEvent
from app.models.matching import MatchEvent
from app.services.auth_service import register_user, authenticate_user
from app.services.asset_service import register_new_asset
from app.watermarking.engine import watermark_engine
from app.blockchain.service import blockchain_service
from app.storage.service import storage_service
from app.schemas.user import UserRegister


def seed():
    print("Initializing VERITY database schema...")
    init_db()
    db = SessionLocal()

    print("Creating standard demo accounts...")
    accounts = [
        {"email": "admin@verity.org", "password": "VerityAdminPass2026!", "display_name": "VERITY Administrator", "role": "admin"},
        {"email": "researcher@verity.org", "password": "VerityResearchPass2026!", "display_name": "Dr. Elena Rostova", "role": "researcher"},
        {"email": "creator@verity.org", "password": "VerityCreatorPass2026!", "display_name": "Marcus Sterling (Photographer)", "role": "user"}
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
        print(f"  Account ready: {u.email} ({u.role})")

    creator = users["creator@verity.org"]
    researcher = users["researcher@verity.org"]

    print("\nRegistering sample demo assets...")

    # 1. Sample Original Photograph
    arr = np.random.randint(60, 220, (300, 300, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    photo_bytes = buf.getvalue()

    photo_asset, photo_receipt = register_new_asset(
        db=db,
        user=creator,
        filename="highlands_landscape_raw.png",
        file_bytes=photo_bytes,
        claim_type="original_creator",
        claim_statement="Original high-resolution landscape photograph captured in Scottish Highlands."
    )
    print(f"  Registered Photograph: {photo_asset.asset_uuid} (SHA-256: {photo_asset.original_sha256[:16]}...)")

    # Anchor photo to blockchain
    photo_bc = blockchain_service.anchor_version(db, photo_asset.id)
    print(f"    Anchored on EVM Blockchain: TX {photo_bc.transaction_hash[:20]}... Block #{photo_bc.block_number}")

    # Embed DCT invisible watermark
    wm_img = watermark_engine.embed_dct_watermark(img, photo_asset.asset_uuid)
    wm_buf = io.BytesIO()
    wm_img.save(wm_buf, "PNG")
    wm_storage_key, wm_sha, _ = storage_service.save_bytes(wm_buf.getvalue(), f"protected_{photo_asset.asset_uuid}.png", subfolder="watermarked")
    print(f"    Embedded Invisible DCT Watermark (Storage: {wm_storage_key})")

    # 2. Sample Research Whitepaper PDF
    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(100, 720, "VERITY Technical Specification & Provenance Whitepaper")
    c.setFont("Helvetica", 10)
    c.drawString(100, 690, "Author: Dr. Elena Rostova • Digital Trust Research Lab")
    c.drawString(100, 660, "Abstract: Exploring multi-modal AI forensics, frequency spectral analysis, and smart contract anchoring.")
    c.save()
    pdf_bytes = pdf_buf.getvalue()

    paper_asset, paper_receipt = register_new_asset(
        db=db,
        user=researcher,
        filename="verity_research_whitepaper.pdf",
        file_bytes=pdf_bytes,
        claim_type="original_creator",
        claim_statement="Peer-reviewed digital forensics research paper registered for academic priority."
    )
    print(f"  Registered Document: {paper_asset.asset_uuid} (SHA-256: {paper_asset.original_sha256[:16]}...)")
    paper_bc = blockchain_service.anchor_version(db, paper_asset.id)
    print(f"    Anchored on EVM Blockchain: TX {paper_bc.transaction_hash[:20]}... Block #{paper_bc.block_number}")

    # 3. Create Monitoring Source & Discovery Alert Event
    print("\nCreating demo monitoring discovery alert...")
    source = MonitoringSource(
        user_id=creator.id,
        source_type="public_feed",
        source_configuration='{"feed_name": "Global Art Discovery", "target_domain": "public-media-aggregator.net"}',
        enabled=True
    )
    db.add(source)
    db.flush()

    discovery = DiscoveryEvent(
        source_id=source.id,
        source_url="https://public-media-aggregator.net/galleries/landscape-copy-7712.jpg",
        content_hash=photo_asset.original_sha256,
        retrieval_status="success",
        raw_evidence=f'{{"matches": [{{"matching_asset_id": "{photo_asset.id}", "matching_asset_uuid": "{photo_asset.asset_uuid}", "similarity_score": 0.94, "matching_technique": "DCT Perceptual Hash (Hamming distance: 2/64)", "evidence": {{"hamming_distance": 2}}}}]}}',
        status="suspected_unauthorized_reuse"
    )
    db.add(discovery)
    db.commit()
    print("  Created reuse alert for detected online copy: status='suspected_unauthorized_reuse'")

    db.close()
    print("\nDemo seed data successfully generated!")
    print("Default Login Credentials:")
    print("  Administrator: admin@verity.org      / VerityAdminPass2026!")
    print("  Researcher:    researcher@verity.org / VerityResearchPass2026!")
    print("  Creator:       creator@verity.org    / VerityCreatorPass2026!")


if __name__ == "__main__":
    seed()

