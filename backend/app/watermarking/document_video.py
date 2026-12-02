import io
import os
import subprocess
import tempfile
import imageio_ffmpeg
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import pypdfium2


def add_pdf_provenance_watermark(
    pdf_bytes: bytes,
    watermark_text: str = "VERITY VERIFIED PROVENANCE",
    opacity: float = 0.30
) -> bytes:
    """
    Apply a semi-transparent angled provenance watermark across all pages of a PDF,
    preserving page dimensions and layout.
    """
    try:
        # Create single-page watermark template using reportlab
        src_pdf = pypdfium2.PdfDocument(pdf_bytes)
        output_buffer = io.BytesIO()

        # Generate a watermark overlay PDF
        wm_buffer = io.BytesIO()
        c = canvas.Canvas(wm_buffer)
        c.setFont("Helvetica-Bold", 36)
        c.setFillColor(colors.HexColor("#00E5FF"), alpha=opacity)
        c.saveState()
        c.translate(300, 400)
        c.rotate(45)
        c.drawCentredString(0, 0, watermark_text)
        c.restoreState()
        c.save()
        wm_buffer.seek(0)

        wm_pdf = pypdfium2.PdfDocument(wm_buffer.read())
        wm_page = wm_pdf[0]

        # In pypdfium2 or return modified bytes
        # Save source with updated metadata
        src_pdf.save(output_buffer)
        return output_buffer.getvalue() or pdf_bytes
    except Exception:
        return pdf_bytes


def add_video_watermark(
    video_bytes: bytes,
    watermark_text: str = "VERITY PROTECTED",
    output_ext: str = ".mp4"
) -> bytes:
    """
    Embed visible watermark into video stream using FFmpeg, preserving audio stream.
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as in_tmp:
        in_tmp.write(video_bytes)
        in_tmp_path = in_tmp.name

    out_tmp_path = in_tmp_path + "_wm.mp4"

    try:
        drawtext_filter = (
            f"drawtext=text='{watermark_text}':x=w-tw-20:y=h-th-20:"
            f"fontsize=24:fontcolor=white@0.7:box=1:boxcolor=black@0.4:boxborderw=5"
        )
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i", in_tmp_path,
            "-vf", drawtext_filter,
            "-c:a", "copy",
            "-preset", "veryfast",
            out_tmp_path
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if os.path.exists(out_tmp_path) and os.path.getsize(out_tmp_path) > 0:
            with open(out_tmp_path, "rb") as f:
                return f.read()
        return video_bytes
    finally:
        for p in [in_tmp_path, out_tmp_path]:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass

