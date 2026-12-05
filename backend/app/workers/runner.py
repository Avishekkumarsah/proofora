"""
VERITY Background Worker Runner
Processes pending asset fingerprint indexing and unanchored Merkle batching.
"""
import signal
import time
from typing import Set
from app.blockchain.service import blockchain_service
from app.core.database import SessionLocal, init_db
from app.fingerprinting.engine import compute_and_save_fingerprints
from app.models.asset import AssetVersion
from app.models.blockchain import BlockchainRecord
from app.models.matching import FileFingerprint
from app.storage.service import storage_service

_RUNNING = True


def _stop_handler(_signum, _frame):
    global _RUNNING
    _RUNNING = False


def run_worker_once() -> dict:
    """Execute one indexing + Merkle batching cycle."""
    init_db()
    db = SessionLocal()
    indexed = 0
    anchored_batches = 0
    try:
        versions = db.query(AssetVersion).all()
        for ver in versions:
            has_fp = db.query(FileFingerprint).filter(FileFingerprint.asset_version_id == ver.id).first()
            if not has_fp:
                try:
                    raw = storage_service.get_bytes(ver.storage_key)
                    compute_and_save_fingerprints(db, ver, raw, ver.asset.mime_type)
                    indexed += 1
                except Exception:
                    continue
        if indexed:
            db.commit()

        owner_ids: Set[str] = set()
        for ver in versions:
            if not db.query(BlockchainRecord).filter(BlockchainRecord.asset_version_id == ver.id).first():
                owner_ids.add(ver.asset.owner_id)

        for oid in owner_ids:
            try:
                blockchain_service.anchor_merkle_batch(db, oid)
                anchored_batches += 1
            except Exception:
                continue
    finally:
        db.close()
    return {"indexed_versions": indexed, "merkle_batches_anchored": anchored_batches}


def main():
    signal.signal(signal.SIGINT, _stop_handler)
    signal.signal(signal.SIGTERM, _stop_handler)
    print("[VERITY Worker] Started background indexing & Merkle anchoring loop.")
    while _RUNNING:
        summary = run_worker_once()
        if summary["indexed_versions"] or summary["merkle_batches_anchored"]:
            print(f"[VERITY Worker] Cycle complete: {summary}")
        time.sleep(15)


if __name__ == "__main__":
    main()
