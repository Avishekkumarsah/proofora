import pytest
from app.services.monitoring_service import is_ssrf_safe_url
from app.storage.service import storage_service


def test_ssrf_protection():
    # Loopback targets must be blocked
    safe, msg = is_ssrf_safe_url("http://localhost:8000/internal")
    assert safe is False
    assert "SSRF" in msg

    safe, msg = is_ssrf_safe_url("http://127.0.0.1:9000/minio/admin")
    assert safe is False

    safe, msg = is_ssrf_safe_url("http://169.254.169.254/latest/meta-data")
    assert safe is False

    # Disallowed protocols
    safe, msg = is_ssrf_safe_url("file:///etc/passwd")
    assert safe is False
    assert "protocol" in msg.lower()

    safe, msg = is_ssrf_safe_url("ftp://example.com/test")
    assert safe is False


def test_path_traversal_protection():
    with pytest.raises(ValueError, match="path traversal"):
        storage_service._safe_local_path("../../windows/system32/cmd.exe")

    with pytest.raises(ValueError, match="path traversal"):
        storage_service._safe_local_path("uploads/../../../etc/passwd")

