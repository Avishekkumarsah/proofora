from fastapi import HTTPException
import pytest
from app.core.media_utils import validate_file_content
from app.services.url_fetcher import is_ssrf_safe_url


def test_ssrf_protection():
    safe, msg = is_ssrf_safe_url("http://localhost:8000/internal")
    assert safe is False
    assert "SSRF" in msg

    safe, msg = is_ssrf_safe_url("http://127.0.0.1:9000/admin")
    assert safe is False

    safe, msg = is_ssrf_safe_url("http://169.254.169.254/latest/meta-data")
    assert safe is False

    safe, msg = is_ssrf_safe_url("file:///etc/passwd")
    assert safe is False
    assert "protocol" in msg.lower()

    safe, msg = is_ssrf_safe_url("ftp://example.com/test")
    assert safe is False


def test_file_validation_magic_bytes_and_empty_rejection():
    with pytest.raises(HTTPException) as exc_info:
        validate_file_content(b"", "empty.png")
    assert exc_info.value.status_code == 400

    with pytest.raises(HTTPException) as unsupported_exc:
        validate_file_content(b"\x00\x01\x02\x03", "evil.exe")
    assert unsupported_exc.value.status_code == 415

    # Malware / active payload rejection (PE executable & PDF JavaScript)
    with pytest.raises(HTTPException) as pe_exc:
        validate_file_content(b"MZ" + b"\x00" * 64, "masked.png")
    assert pe_exc.value.status_code == 400
    assert "Security check" in pe_exc.value.detail

    with pytest.raises(HTTPException) as pdf_js_exc:
        validate_file_content(b"%PDF-1.4\n1 0 obj\n<< /JavaScript (app.alert(1)) >>\nendobj", "script.pdf")
    assert pdf_js_exc.value.status_code == 400
