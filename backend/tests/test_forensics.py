import io
import pytest
import numpy as np
from PIL import Image
from app.forensics.image_analyzer import image_analyzer


def test_image_forensics_analysis():
    # Create test image with synthetic gradient
    x = np.linspace(0, 1, 256)
    y = np.linspace(0, 1, 256)
    xx, yy = np.meshgrid(x, y)
    arr = (np.sin(xx * 10) * 127 + 128).astype(np.uint8)
    rgb = np.stack([arr, arr, arr], axis=-1)
    img = Image.fromarray(rgb, "RGB")

    buf = io.BytesIO()
    img.save(buf, "PNG")
    file_bytes = buf.getvalue()

    result = image_analyzer.analyze(file_bytes, "gradient_test.png")

    assert result.verdict in [
        "Likely AI-generated",
        "Possible manipulation",
        "No strong indicators detected",
        "Inconclusive"
    ]
    assert 0.0 <= result.confidence_score <= 1.0
    assert result.is_calibrated is True
    assert result.ela_analysis.ela_computed is True
    assert len(result.limitations) > 0
    assert result.exact_sha256 is not None
    assert len(result.perceptual_hash) > 0

