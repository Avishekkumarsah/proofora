import io
import pytest
import numpy as np
from PIL import Image
from app.watermarking.engine import watermark_engine


def test_dct_watermark_embed_extract_and_robustness():
    arr = np.random.randint(50, 200, (256, 256, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    payload = "VERITY-ASSET-WM01"

    # 1. Embed DCT invisible watermark
    wm_img = watermark_engine.embed_dct_watermark(img, payload)
    extracted = watermark_engine.extract_dct_watermark(wm_img)
    assert extracted == payload

    # 2. Test robustness against 80% JPEG re-encoding
    buf = io.BytesIO()
    wm_img.save(buf, "JPEG", quality=80)
    buf.seek(0)
    reencoded_img = Image.open(buf)
    extracted_after_jpeg = watermark_engine.extract_dct_watermark(reencoded_img)
    assert extracted_after_jpeg == payload


def test_visible_watermark():
    arr = np.full((200, 200, 3), 150, dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")

    vis_img = watermark_engine.embed_visible_watermark(
        image=img,
        text="VERITY COPYRIGHT PROTECTED",
        opacity=0.4,
        position="center"
    )
    assert vis_img.size == (200, 200)
    # Ensure visual modification occurred
    assert not np.array_equal(np.array(img), np.array(vis_img))


def test_lsb_steganography():
    arr = np.random.randint(50, 200, (200, 200, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    secret = "SECURE_METADATA_PAYLOAD_XYZ"

    steg_img = watermark_engine.embed_lsb_steganography(img, secret)
    extracted_secret = watermark_engine.extract_lsb_steganography(steg_img)
    assert extracted_secret == secret

