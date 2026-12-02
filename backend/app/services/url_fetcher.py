import ipaddress
import socket
import urllib.parse
from typing import Dict, Optional, Tuple
import requests  # type: ignore[import-untyped]


def is_ssrf_safe_url(url: str) -> Tuple[bool, str]:
    """
    Validate target URL against Server-Side Request Forgery (SSRF).
    Blocks private IP addresses, loopback, link-local, multicast, and non-http(s) schemes.
    """
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False, f"Unsupported URL protocol '{parsed.scheme}'. Only http and https permitted."

        hostname = parsed.hostname
        if not hostname:
            return False, "Invalid URL: missing hostname."

        if hostname.lower() in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            return False, "SSRF Protection: Access to localhost or loopback is strictly prohibited."

        try:
            addr_infos = socket.getaddrinfo(hostname, None)
            if not addr_infos:
                return False, f"DNS resolution returned no addresses for '{hostname}'."

            for info in addr_infos:
                ip_str = str(info[4][0]).split("%")[0]
                ip_obj = ipaddress.ip_address(ip_str)
                if (
                    ip_obj.is_private
                    or ip_obj.is_loopback
                    or ip_obj.is_link_local
                    or ip_obj.is_multicast
                    or ip_obj.is_reserved
                    or ip_obj.is_unspecified
                    or getattr(ip_obj, "is_site_local", False)
                ):
                    return False, f"SSRF Protection: Domain resolves to private or restricted IP address ({ip_str})."
        except socket.gaierror:
            return False, f"DNS resolution failed for hostname '{hostname}'."

        return True, "URL is safe for retrieval."
    except Exception as exc:
        return False, f"URL validation error: {str(exc)}"


def _safe_fetch_url(
    url: str,
    headers: Dict[str, str],
    max_bytes: int,
    max_redirects: int = 5,
) -> Tuple[Optional[bytes], str, Optional[str], Optional[str]]:
    """
    Fetch a public URL while re-checking SSRF rules on every redirect and capping payload size.
    Returns (file_bytes, mime_type, error_status, error_message).
    """
    current_url = url
    for _ in range(max_redirects + 1):
        is_safe, msg = is_ssrf_safe_url(current_url)
        if not is_safe:
            return None, "", "ssrf_rejected", msg

        resp = requests.get(current_url, headers=headers, timeout=10, stream=True, allow_redirects=False)
        if resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get("location")
            resp.close()
            if not location:
                return None, "", "http_error", "Redirect response missing Location header."
            current_url = urllib.parse.urljoin(current_url, location)
            continue

        if resp.status_code != 200:
            code = resp.status_code
            resp.close()
            return None, "", "http_error", f"Target server returned HTTP {code}"

        content_length = resp.headers.get("content-length")
        if content_length and content_length.isdigit() and int(content_length) > max_bytes:
            resp.close()
            return None, "", "oversized", "Target content exceeds maximum download size limit."

        chunks = []
        total = 0
        for chunk in resp.iter_content(chunk_size=65536):
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                resp.close()
                return None, "", "oversized", "Target content exceeds maximum download size limit."
            chunks.append(chunk)
        mime_type = resp.headers.get("content-type", "").split(";")[0].strip() or "application/octet-stream"
        resp.close()
        return b"".join(chunks), mime_type, None, None

    return None, "", "too_many_redirects", "Exceeded maximum safe redirect limit."
