import io
import numpy as np
from PIL import Image
from app.services.matching_service import matching_service
from app.fingerprinting.engine import compute_phash, hamming_distance


def test_side_by_side_image_comparison():
    arr = np.random.randint(40, 220, (200, 200, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr, "RGB").save(buf, "PNG")
    orig_bytes = buf.getvalue()

    # Exact match
    exact = matching_service.compare_two_files(
        orig_bytes, "a.png", "image/png", orig_bytes, "b.png", "image/png"
    )
    assert exact["exact_binary_match"] is True
    assert exact["similarity_score"] == 1.0

    # Perceptual match on slightly modified variant
    mod_arr = np.clip(arr.astype(int) + 5, 0, 255).astype(np.uint8)
    mod_buf = io.BytesIO()
    Image.fromarray(mod_arr, "RGB").save(mod_buf, "PNG")
    mod_bytes = mod_buf.getvalue()

    approx = matching_service.compare_two_files(
        orig_bytes, "orig.png", "image/png", mod_bytes, "var.png", "image/png"
    )
    assert approx["exact_binary_match"] is False
    assert approx["similarity_score"] >= 0.85
    assert hamming_distance(compute_phash(Image.open(io.BytesIO(orig_bytes))), compute_phash(Image.open(io.BytesIO(mod_bytes)))) <= 6
