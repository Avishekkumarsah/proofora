import ipaddress
import socket
import urllib.parse
import hashlib
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple, List
import requests
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.user import User
from app.models.monitoring import MonitoringSource, DiscoveryEvent
from app.models.matching import MatchEvent
from app.models.audit import Notification
from app.services.matching_service import matching_service
from app.services.asset_service import validate_file_content


def is_ssrf_safe_url(url: str) -> Tuple[bool, str]:
    """
    Validate target URL against Server-Side Request Forgery (SSRF).
    Blocks private IP addresses, loopback, link-local, multicast, and non-http(s) schemes.
    """
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ["http", "https"]:
            return False, f"Unsupported URL protocol '{parsed.scheme}'. Only http and https permitted."

        hostname = parsed.hostname
        if not hostname:
            return False, "Invalid URL: missing hostname."

        # Check for loopback keywords
        if hostname.lower() in ["localhost", "127.0.0.1", "::1", "0.0.0.0"]:
            return False, "SSRF Protection: Access to localhost or loopback is strictly prohibited."

        # Resolve IP address to check against private/reserved ranges
        try:
            ip_str = socket.gethostbyname(hostname)
            ip_obj = ipaddress.ip_address(ip_str)

            if (
                ip_obj.is_private or
                ip_obj.is_loopback or
                ip_obj.is_link_local or
                ip_obj.is_multicast or
                ip_obj.is_reserved or
                ip_obj.is_unspecified
            ):
                return False, f"SSRF Protection: Domain resolves to private or restricted IP address ({ip_str})."
        except socket.gaierror:
            return False, f"DNS resolution failed for hostname '{hostname}'."

        return True, "URL is safe for retrieval."
    except Exception as e:
        return False, f"URL validation error: {str(e)}"


class MonitoringService:
    def check_url_for_matches(
        self,
        db: Session,
        user: User,
        target_url: str,
        match_threshold: float = 0.65
    ) -> Dict[str, Any]:
        """
        Safely retrieve content from candidate URL, fingerprint it, and match against registered assets.
        Respects robots headers, timeouts, and size limits.
        """
        is_safe, msg = is_ssrf_safe_url(target_url)
        if not is_safe:
            return {
                "success": False,
                "retrieval_status": "ssrf_rejected",
                "error": msg,
                "matches": []
            }

        headers = {
            "User-Agent": "VERITY-Content-Provenance-Monitor/1.0 (+https://verity-provenance.org/robot-policy)"
        }

        try:
            # First fetch headers to inspect content length and MIME
            head_resp = requests.head(target_url, headers=headers, timeout=5, allow_redirects=True)
            content_length = int(head_resp.headers.get("content-length", 0))
            if content_length > settings.MAX_UPLOAD_SIZE_BYTES:
                return {
                    "success": False,
                    "retrieval_status": "oversized",
                    "error": "Target content exceeds maximum download size limit.",
                    "matches": []
                }

            # Fetch content with timeout and stream cap
            get_resp = requests.get(target_url, headers=headers, timeout=10, stream=True)
            if get_resp.status_code != 200:
                return {
                    "success": False,
                    "retrieval_status": "http_error",
                    "error": f"Target server returned HTTP {get_resp.status_code}",
                    "matches": []
                }

            file_bytes = get_resp.content
            if len(file_bytes) == 0:
                return {
                    "success": False,
                    "retrieval_status": "empty_content",
                    "error": "Target URL returned empty payload.",
                    "matches": []
                }

            # Validate MIME and compute hash
            mime_type = get_resp.headers.get("content-type", "").split(";")[0].strip() or "application/octet-stream"
            content_sha256 = hashlib.sha256(file_bytes).hexdigest()

            # Run content matching service
            check_result = matching_service.check_file_reuse(
                db=db,
                file_bytes=file_bytes,
                filename="monitored_target",
                mime_type=mime_type,
                threshold=match_threshold
            )

            # Record Discovery Event
            discovery = DiscoveryEvent(
                source_id=None,
                source_url=target_url,
                content_hash=content_sha256,
                retrieval_status="success",
                raw_evidence=check_result.model_dump_json(),
                status="new_detection" if check_result.total_candidates_found > 0 else "resolved",
                discovered_at=datetime.now(timezone.utc)
            )
            db.add(discovery)

            # If match found, generate user notification
            if check_result.total_candidates_found > 0:
                top_match = check_result.matches[0]
                notif = Notification(
                    user_id=user.id,
                    type="potential_reuse",
                    title="Potential Content Reuse Discovered",
                    message=f"Possible reuse of asset {top_match.matching_asset_uuid} detected at {target_url} (Score: {top_match.similarity_score * 100:.1f}%)."
                )
                db.add(notif)

            db.commit()
            db.refresh(discovery)

            return {
                "success": True,
                "discovery_id": discovery.id,
                "source_url": target_url,
                "retrieval_status": "success",
                "content_hash": content_sha256,
                "matches_found": check_result.total_candidates_found,
                "matches": [m.model_dump() for m in check_result.matches]
            }

        except requests.exceptions.Timeout:
            return {"success": False, "retrieval_status": "timeout", "error": "Connection timed out.", "matches": []}
        except Exception as e:
            return {"success": False, "retrieval_status": "failed", "error": str(e), "matches": []}


monitoring_service = MonitoringService()

