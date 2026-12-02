import io
import pytest
import numpy as np
from PIL import Image
from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.services.asset_service import register_new_asset
from app.services.matching_service import matching_service
from app.fingerprinting.engine import hamming_distance, compute_phash


@pytest.fixture(scope="module")
def db():
    init_db()
    session = SessionLocal()
    user = session.query(User).first()
    yield session, user
    session.close()


def test_exact_and_approximate_matching(db):
    session, user = db

    # Create original image
    arr = np.random.randint(40, 220, (200, 200, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    orig_bytes = buf.getvalue()

    # Register original
    asset, _ = register_new_asset(
        db=session,
        user=user,
        filename="match_target.png",
        file_bytes=orig_bytes
    )

    # 1. Exact match test
    exact_res = matching_service.check_file_reuse(session, orig_bytes, "exact_copy.png", "image/png")
    assert exact_res.is_exact_match is True
    assert exact_res.matches[0].matching_asset_id == asset.id
    assert exact_res.matches[0].similarity_score == 1.0

    # 2. Perceptual match test on slightly modified variant
    mod_arr = np.clip(arr.astype(int) + 5, 0, 255).astype(np.uint8)
    mod_img = Image.fromarray(mod_arr, "RGB")
    mod_buf = io.BytesIO()
    mod_img.save(mod_buf, "PNG")
    mod_bytes = mod_buf.getvalue()

    approx_res = matching_service.check_file_reuse(session, mod_bytes, "variant.png", "image/png")
    assert approx_res.total_candidates_found >= 1
    top_match = approx_res.matches[0]
    assert top_match.matching_asset_id == asset.id
    assert top_match.similarity_score >= 0.85

