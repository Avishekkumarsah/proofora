import io
import uuid
import numpy as np
from PIL import Image
from reportlab.pdfgen import canvas  # type: ignore[import-untyped]
from fastapi import HTTPException, UploadFile
from fastapi.security import HTTPAuthorizationCredentials

from app.core.database import SessionLocal
from app.main import health_check
from app.api.v1 import auth, media, matches
from app.schemas.user import UserRegister, UserLogin
from app.services.auth_service import get_current_user


class _SyncUploadFile(UploadFile):
    async def read(self, size: int = -1) -> bytes:
        return self.file.read(size)


def _run_sync_coro(coro):
    try:
        while True:
            coro.send(None)
    except StopIteration as exc:
        return exc.value


def _make_png_bytes(width: int = 192, height: int = 192, info: dict | None = None) -> bytes:
    arr = np.random.randint(40, 210, (height, width, 3), dtype=np.uint8)
    buf = io.BytesIO()
    img = Image.fromarray(arr, "RGB")
    if info:
        from PIL import PngImagePlugin
        meta = PngImagePlugin.PngInfo()
        for k, v in info.items():
            meta.add_text(k, v)
        img.save(buf, "PNG", pnginfo=meta)
    else:
        img.save(buf, "PNG")
    return buf.getvalue()


def _make_pdf_bytes(text: str = "VERITY Test Document Content for AI Analysis") -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.save()
    return buf.getvalue()


def _create_user_and_token(db, prefix: str = "apiuser"):
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@verity.org"
    tok = auth.register(
        UserRegister(email=email, password="StrongPassword!123", display_name=f"User {prefix}"),
        db=db,
    )
    user = get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=tok.access_token), db=db)
    return user, tok.access_token


def test_health_and_auth_flow():
    h = health_check()
    assert h["status"] == "healthy"
    assert "ml_enabled" in h

    db = SessionLocal()
    try:
        user, token = _create_user_and_token(db, "authflow")
        me = auth.get_me(current_user=user)
        assert me.email == user.email

        login_tok = auth.login(UserLogin(email=str(user.email), password="StrongPassword!123"), db=db)
        assert login_tok.access_token
        assert token
    finally:
        db.close()


def test_anonymous_image_and_generator_marker_detection():
    db = SessionLocal()
    try:
        # Analyze image without authentication
        png_bytes = _make_png_bytes(160, 160, info={"parameters": "Steps: 20, Sampler: DPM++ 2M, Model: Flux"})
        an = _run_sync_coro(
            media.analyze_media_file(
                file=_SyncUploadFile(filename="midjourney_render.png", file=io.BytesIO(png_bytes)),
                current_user=None,
                db=db,
            )
        )
        assert an["category"] == "image"
        assert an["result"].verdict == "AI-Generated"
        assert len(an["result"].generator_markers_found) >= 1

        job_id = an["job_id"]
        pdf_r = media.download_forensic_pdf_report(job_id, current_user=None, db=db)
        assert pdf_r.media_type == "application/pdf"
        assert bytes(pdf_r.body).startswith(b"%PDF-")

        # Delete entry cleanly
        del_res = media.delete_analysis_job(job_id, current_user=None, db=db)
        assert "deleted" in del_res["message"].lower()
    finally:
        db.close()


def test_document_and_pasted_text_ai_detection():
    db = SessionLocal()
    try:
        ai_text = (
            "In today's digital landscape, artificial intelligence plays a crucial role in transforming "
            "workflows across industries. Furthermore, it is important to note that automated tools "
            "provide a comprehensive overview of complex datasets. Moreover, these innovations serve as "
            "a testament to computational efficiency. Consequently, organizations continue to adopt them."
        )
        text_res = media.analyze_raw_text(
            media.TextAnalyzeRequest(text=ai_text, title="Sample Essay"),
            current_user=None,
            db=db,
        )
        assert text_res["category"] == "document"
        assert text_res["result"].verdict == "AI-Generated"
        assert len(text_res["result"].llm_pattern_hits) >= 3

        # PDF document analysis
        pdf_bytes = _make_pdf_bytes(ai_text[:120])
        pdf_res = _run_sync_coro(
            media.analyze_media_file(
                file=_SyncUploadFile(filename="essay.pdf", file=io.BytesIO(pdf_bytes)),
                current_user=None,
                db=db,
            )
        )
        assert pdf_res["category"] == "document"
        assert pdf_res["result"].word_count > 10
    finally:
        db.close()


def test_url_ssrf_defense_and_compare_files():
    db = SessionLocal()
    try:
        try:
            media.analyze_public_url(
                media.UrlAnalyzeRequest(url="http://127.0.0.1:8000/health"),
                current_user=None,
                db=db,
            )
            assert False, "Expected SSRF rejection HTTPException"
        except HTTPException as exc:
            assert exc.status_code == 400
            assert "SSRF" in exc.detail

        png_a = _make_png_bytes(160, 160)
        cmp_res = _run_sync_coro(
            matches.compare_two_files_endpoint(
                file_a=_SyncUploadFile(filename="a.png", file=io.BytesIO(png_a)),
                file_b=_SyncUploadFile(filename="b.png", file=io.BytesIO(png_a)),
            )
        )
        assert cmp_res["exact_binary_match"] is True
        assert cmp_res["similarity_score"] == 1.0
    finally:
        db.close()


def test_sightengine_integration_and_fallback():
    from unittest.mock import patch
    from app.forensics.image_analyzer import image_analyzer

    png_bytes = _make_png_bytes(160, 160)
    mock_payload = {"ai_probability": 0.97, "generators": {"flux": 0.94, "midjourney": 0.02}}

    with patch("app.forensics.image_analyzer.sightengine_client.analyze_image", return_value=mock_payload):
        res = image_analyzer.analyze(png_bytes, "mirror_selfie.png", use_ml=True)
        assert res.verdict == "AI-Generated"
        assert res.ai_probability >= 0.95
        assert "Sightengine" in (res.ml_model_used or "")
        assert any("Flux (94%)" in kf for kf in res.key_findings)

    # Video keyframe fallback via Sightengine /check.json + local unanimity
    from app.forensics.video_analyzer import video_analyzer
    with open("sample_test_data/03_sample_test_video.mp4", "rb") as vf:
        vid_bytes = vf.read()
    with (
        patch("app.forensics.video_analyzer.sightengine_client.is_configured", return_value=True),
        patch("app.forensics.video_analyzer.sightengine_client.analyze_video", return_value=None),
        patch(
            "app.forensics.video_analyzer.sightengine_client.analyze_image",
            return_value={"ai_probability": 0.96, "genai_score": 0.96, "deepfake_score": 0.02, "generators": {}},
        ),
    ):
        vres = video_analyzer.analyze(vid_bytes, "test_ai_clip.mp4", max_frames=4)
        assert vres.overall_verdict == "AI-Generated"
        assert vres.ai_probability >= 0.94
        assert "Sightengine" in (vres.ml_model_used or "")

    # Graceful fallback when Sightengine returns None (unconfigured or offline)
    with patch("app.forensics.image_analyzer.sightengine_client.analyze_image", return_value=None):
        fb = image_analyzer.analyze(png_bytes, "fallback.png", use_ml=False)
        assert fb.verdict in ("AI-Generated", "Human", "Human (Manipulated)", "Inconclusive")
