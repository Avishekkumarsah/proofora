import pytest
from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.models.asset import Asset
from app.blockchain.service import blockchain_service


@pytest.fixture(scope="module")
def db():
    init_db()
    session = SessionLocal()
    user = session.query(User).first()
    asset = session.query(Asset).filter(Asset.owner_id == user.id).first()
    yield session, asset
    session.close()


def test_blockchain_commitment_and_independent_verification(db):
    session, asset = db
    assert asset is not None

    record = blockchain_service.anchor_version(session, asset.id)
    assert record.id is not None
    assert record.commitment.startswith("0x")
    assert record.transaction_hash.startswith("0x")
    assert record.confirmation_status == "anchored"

    # Independent verification
    verify_result = blockchain_service.verify_commitment_independently(session, record.commitment)
    assert verify_result.verified is True
    assert verify_result.commitment_on_chain == record.commitment

    # Tampered commitment verification must fail
    fake_commitment = "0x" + "0" * 64
    fake_result = blockchain_service.verify_commitment_independently(session, fake_commitment)
    assert fake_result.verified is False

