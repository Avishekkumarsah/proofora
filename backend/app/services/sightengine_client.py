import logging
from typing import Any, Dict, Optional
import requests  # type: ignore[import-untyped]
from app.core.config import settings

logger = logging.getLogger(__name__)

_SIGHTENGINE_IMAGE_URL = "https://api.sightengine.com/1.0/check.json"
_SIGHTENGINE_VIDEO_URL = "https://api.sightengine.com/1.0/video/check-sync.json"


class SightengineClient:
    """Client for Sightengine (`genai,deepfake`) detection with graceful local fallback."""

    def __init__(self):
        self._video_endpoint_blocked = False

    def is_configured(self) -> bool:
        return bool(
            settings.ENABLE_ML_MODELS
            and settings.SIGHTENGINE_API_USER.strip()
            and settings.SIGHTENGINE_API_SECRET.strip()
        )

    def analyze_image(
        self,
        file_bytes: bytes,
        filename: str = "image.jpg",
        include_deepfake: bool = True,
    ) -> Optional[Dict[str, Any]]:
        """
        Query Sightengine `/1.0/check.json` (`genai,deepfake`) on image bytes.
        Returns {"ai_probability": float, "genai_score": float, "deepfake_score": Optional[float], "generators": dict}
        or None if unconfigured/failed.
        """
        if not self.is_configured():
            return None

        model_candidates = ("genai,deepfake", "genai") if include_deepfake else ("genai",)
        for models_param in model_candidates:
            try:
                resp = requests.post(
                    _SIGHTENGINE_IMAGE_URL,
                    data={
                        "models": models_param,
                        "api_user": settings.SIGHTENGINE_API_USER.strip(),
                        "api_secret": settings.SIGHTENGINE_API_SECRET.strip(),
                    },
                    files={"media": (filename or "image.jpg", file_bytes)},
                    timeout=15,
                )
                if resp.status_code != 200:
                    if models_param == "genai,deepfake" and resp.status_code in (400, 403):
                        continue
                    logger.warning("Sightengine image API returned HTTP %s", resp.status_code)
                    return None
                payload = resp.json()
                if payload.get("status") != "success":
                    if models_param == "genai,deepfake":
                        continue
                    logger.warning("Sightengine image API unsuccessful: %s", payload.get("error"))
                    return None

                type_obj = payload.get("type") or {}
                if "ai_generated" not in type_obj:
                    return None

                genai_score = float(type_obj["ai_generated"])
                deepfake_raw = type_obj.get("deepfake")
                deepfake_score = float(deepfake_raw) if deepfake_raw is not None else None
                combined_score = max(genai_score, deepfake_score or 0.0)

                return {
                    "ai_probability": combined_score,
                    "genai_score": genai_score,
                    "deepfake_score": deepfake_score,
                    "generators": dict(type_obj.get("ai_generators") or {}),
                }
            except Exception as exc:
                logger.warning("Sightengine image call failed, falling back to local ensemble: %s", exc)
                return None
        return None

    def analyze_video(self, video_bytes: bytes, filename: str = "video.mp4") -> Optional[Dict[str, Any]]:
        """
        Query Sightengine `/1.0/video/check-sync.json` if plan supports it.
        When free-plan restriction (error code 3701) is returned, caches the flag and
        returns None so `video_analyzer` evaluates keyframes via `/1.0/check.json`.
        """
        if not self.is_configured() or self._video_endpoint_blocked:
            return None
        if len(video_bytes) > 45 * 1024 * 1024:
            return None
        try:
            resp = requests.post(
                _SIGHTENGINE_VIDEO_URL,
                data={
                    "models": "genai,deepfake",
                    "api_user": settings.SIGHTENGINE_API_USER.strip(),
                    "api_secret": settings.SIGHTENGINE_API_SECRET.strip(),
                },
                files={"media": (filename or "video.mp4", video_bytes)},
                timeout=45,
            )
            payload = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            if resp.status_code != 200 or payload.get("status") != "success":
                err_code = (payload.get("error") or {}).get("code")
                if err_code == 3701 or resp.status_code == 400:
                    self._video_endpoint_blocked = True
                logger.warning("Sightengine video endpoint unavailable (HTTP %s, code %s); using keyframe mode.", resp.status_code, err_code)
                return None

            data_obj = payload.get("data") or {}
            frames = list(data_obj.get("frames") or [])
            frame_scores = []
            for frm in frames:
                t_obj = frm.get("type") or {}
                ai_val = t_obj.get("ai_generated", frm.get("ai_generated"))
                df_val = t_obj.get("deepfake", frm.get("deepfake", 0.0))
                if ai_val is not None:
                    frame_scores.append(max(float(ai_val), float(df_val or 0.0)))

            agg_score = data_obj.get("ai_generated")
            if agg_score is None and frame_scores:
                agg_score = sum(frame_scores) / float(len(frame_scores))
            if agg_score is None:
                return None

            return {
                "ai_probability": float(agg_score),
                "generators": dict(data_obj.get("ai_generators") or {}),
                "frames": frames,
            }
        except Exception as exc:
            logger.warning("Sightengine video call failed, using keyframe fallback: %s", exc)
            return None


sightengine_client = SightengineClient()
