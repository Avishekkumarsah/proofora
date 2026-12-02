"""
Generate comprehensive, ready-to-use sample test data for VERITY platform testing:
- Authentic photograph with EXIF camera metadata
- AI-synthesized image with spectral roll-off
- Real valid 3-second MP4 video for video forensics testing
- Original research whitepaper PDF for document provenance
- Modified whitepaper PDF for n-gram reuse detection
- Pre-watermarked image with invisible DCT watermark
- Exact copy and subtle variant for exact/approximate matching tests
"""

import os
import sys
import io
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ExifTags
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import imageio_ffmpeg

root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
output_dir = os.path.join(root_dir, "sample_test_data")
os.makedirs(output_dir, exist_ok=True)

sys.path.insert(0, os.path.join(root_dir, "backend"))
from app.watermarking.engine import watermark_engine


def generate_camera_photo():
    """1. Generate natural photo with realistic EXIF camera metadata."""
    width, height = 640, 480
    img = Image.new("RGB", (width, height), (135, 206, 235))
    draw = ImageDraw.Draw(img)

    # Sun
    draw.ellipse([450, 40, 550, 140], fill=(255, 220, 50))
    # Mountain silhouettes
    draw.polygon([(0, 360), (200, 150), (420, 360)], fill=(90, 100, 110))
    draw.polygon([(260, 360), (450, 180), (640, 360)], fill=(120, 130, 140))
    # Green hills
    draw.polygon([(0, 480), (320, 320), (640, 480)], fill=(46, 139, 87))

    # Add subtle natural texture noise
    arr = np.array(img, dtype=np.int16)
    noise = np.random.normal(0, 8, arr.shape).astype(np.int16)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    res_img = Image.fromarray(arr, "RGB")

    # Build standard camera EXIF metadata using native Pillow getexif
    exif = res_img.getexif()
    # 0x010f: Make, 0x0110: Model, 0x0131: Software, 0x0132: DateTime
    exif[0x010f] = "Canon"
    exif[0x0110] = "Canon EOS R5"
    exif[0x0131] = "Firmware v1.8.1"
    exif[0x0132] = "2026:05:14 10:24:30"

    out_path = os.path.join(output_dir, "01_authentic_camera_photo.jpg")
    res_img.save(out_path, "JPEG", quality=95, exif=exif)
    print(f"[OK] Generated: {out_path}")
    return res_img


def generate_synthetic_image():
    """2. Generate image with characteristics typical of AI generative models."""
    width, height = 512, 512
    # Smooth gradient with artificial repetitive transposed convolution-like patterns
    x = np.linspace(-3, 3, width)
    y = np.linspace(-3, 3, height)
    xx, yy = np.meshgrid(x, y)
    z = np.sin(xx**2 + yy**2)

    # Periodic grid artifact
    grid = 0.25 * np.sin(xx * 32) * np.cos(yy * 32)
    composite = z + grid
    normalized = ((composite - composite.min()) / (composite.max() - composite.min()) * 255).astype(np.uint8)

    # RGB channels
    r = normalized
    g = np.roll(normalized, 10, axis=0)
    b = np.roll(normalized, 20, axis=1)
    rgb = np.stack([r, g, b], axis=-1)

    img = Image.fromarray(rgb, "RGB")
    out_path = os.path.join(output_dir, "02_ai_synthetic_artifact.png")
    img.save(out_path, "PNG")
    print(f"[OK] Generated: {out_path}")


def generate_sample_video():
    """3. Generate a real 3-second 30fps MP4 video using ffmpeg."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_path = os.path.join(output_dir, "03_sample_test_video.mp4")

    # Generate test video pattern with moving clock / shapes via ffmpeg testsrc
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "lavfi",
        "-i", "testsrc=duration=3:size=640x360:rate=30",
        "-vf", "drawtext=text='VERITY FORENSICS TEST':fontsize=24:fontcolor=white:x=(w-text_w)/2:y=30",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        out_path
    ]
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    print(f"[OK] Generated: {out_path} ({os.path.getsize(out_path) / 1024:.1f} KB)")


def generate_whitepapers():
    """4 & 5. Generate original and modified PDF whitepapers for document reuse testing."""
    # Original
    orig_path = os.path.join(output_dir, "04_research_whitepaper.pdf")
    c1 = canvas.Canvas(orig_path, pagesize=letter)
    c1.setFont("Helvetica-Bold", 16)
    c1.drawString(72, 720, "VERITY Technical Specification: Autonomous Digital Provenance")
    c1.setFont("Helvetica", 10)
    c1.drawString(72, 690, "Author: Dr. Elena Rostova • Digital Trust Research Lab")
    c1.drawString(72, 660, "Abstract: This paper outlines the architecture of verifiable digital content provenance.")
    
    body_text_1 = (
        "In the contemporary landscape of digital media synthesis, cryptographic attribution "
        "and perceptual watermarking serve as the foundational pillars of content integrity. "
        "The VERITY platform combines 2D discrete cosine transform (DCT) invisible frequency embedding "
        "with immutable EVM blockchain anchoring."
    )
    c1.drawString(72, 620, body_text_1[:85])
    c1.drawString(72, 605, body_text_1[85:])
    c1.save()
    print(f"[OK] Generated: {orig_path}")

    # Modified Revision
    mod_path = os.path.join(output_dir, "05_modified_whitepaper_revision.pdf")
    c2 = canvas.Canvas(mod_path, pagesize=letter)
    c2.setFont("Helvetica-Bold", 16)
    c2.drawString(72, 720, "VERITY Technical Specification: Autonomous Digital Provenance (Revision B)")
    c2.setFont("Helvetica", 10)
    c2.drawString(72, 690, "Author: Dr. Elena Rostova • Digital Trust Research Lab")
    c2.drawString(72, 660, "Abstract: Extended findings on verifiable digital content provenance.")
    c2.drawString(72, 620, body_text_1[:85])
    c2.drawString(72, 605, body_text_1[85:])
    c2.setFont("Helvetica-Oblique", 9)
    c2.drawString(72, 570, "Supplementary Appendix: Evaluated against 5-gram Jaccard similarity thresholds.")
    c2.save()
    print(f"[OK] Generated: {mod_path}")


def generate_watermarked_and_matching_images(base_img: Image.Image):
    """6, 7 & 8. Generate pre-watermarked, exact copy, and perceptual variant."""
    # Pre-watermarked
    wm_tag = "VERITY-WM-DEMO99"
    wm_img = watermark_engine.embed_dct_watermark(base_img.resize((320, 320)), wm_tag)
    wm_path = os.path.join(output_dir, "06_pre_watermarked_asset.png")
    wm_img.save(wm_path, "PNG")
    print(f"[OK] Generated: {wm_path} (Contains invisible watermark: '{wm_tag}')")

    # Exact copy
    exact_path = os.path.join(output_dir, "07_exact_copy_for_reuse.png")
    base_img.save(exact_path, "PNG")
    print(f"[OK] Generated: {exact_path} (Exact bit-level duplicate)")

    # Subtle perceptual variant (slight brightness shift & corner crop)
    var_arr = np.array(base_img, dtype=int)
    var_arr = np.clip(var_arr + 6, 0, 255).astype(np.uint8)
    var_img = Image.fromarray(var_arr, "RGB")
    var_path = os.path.join(output_dir, "08_subtle_variant_for_phash.png")
    var_img.save(var_path, "PNG")
    print(f"[OK] Generated: {var_path} (Slightly altered variant for perceptual pHash)")


def generate_ela_tampered_image(base_img: Image.Image):
    """9. Generate a spliced image with mismatched JPEG compression levels for ELA detection."""
    # Recompress base at low quality (55), then paste a sharp high-contrast uncompressed patch
    buf = io.BytesIO()
    base_img.save(buf, "JPEG", quality=55)
    buf.seek(0)
    low_q = Image.open(buf).convert("RGB")

    # Create high-frequency uncompressed composite patch
    patch_arr = np.random.randint(20, 235, (180, 220, 3), dtype=np.uint8)
    patch = Image.fromarray(patch_arr, "RGB")
    low_q.paste(patch, (210, 150))

    out_path = os.path.join(output_dir, "09_tampered_splice_ela.jpg")
    low_q.save(out_path, "JPEG", quality=98)
    print(f"[OK] Generated: {out_path} (ELA localized splice test)")


def generate_lsb_stego_image(base_img: Image.Image):
    """10. Generate lossless PNG with embedded LSB steganography payload."""
    steg_payload = "VERITY-STEG-DEMO26"
    steg_img = watermark_engine.embed_lsb_steganography(base_img.resize((320, 320)), steg_payload)
    out_path = os.path.join(output_dir, "10_lsb_stego_asset.png")
    steg_img.save(out_path, "PNG")
    print(f"[OK] Generated: {out_path} (Contains LSB stego payload: '{steg_payload}')")


def generate_video_variant():
    """11. Generate a modified variant of 03_sample_test_video.mp4 for video keyframe comparison."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    src_path = os.path.join(output_dir, "03_sample_test_video.mp4")
    out_path = os.path.join(output_dir, "11_video_variant_for_matching.mp4")
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", src_path,
        "-vf", "eq=brightness=0.05:contrast=1.08",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        out_path,
    ]
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    print(f"[OK] Generated: {out_path} ({os.path.getsize(out_path) / 1024:.1f} KB)")


def generate_docx_and_txt_samples():
    """12, 13 & 14. Generate DOCX original, DOCX revision, and TXT samples."""
    import docx

    shared_para_1 = (
        "Digital content provenance systems establish tamper-evident cryptographic commitments "
        "over original media files, authorship statements, and derivative revisions without exposing "
        "sensitive creator metadata on public ledgers."
    )
    shared_para_2 = (
        "Perceptual hashing and n-gram lexical shingling allow platforms to detect near-duplicate "
        "media and modified document revisions even when formatting or compression changes occur."
    )

    doc1 = docx.Document()
    doc1.add_heading("VERITY Authorship & Provenance Policy", level=1)
    doc1.add_paragraph(shared_para_1)
    doc1.add_paragraph(shared_para_2)
    p1 = os.path.join(output_dir, "12_document_original.docx")
    doc1.save(p1)
    print(f"[OK] Generated: {p1}")

    doc2 = docx.Document()
    doc2.add_heading("VERITY Authorship & Provenance Policy (Revised Edition)", level=1)
    doc2.add_paragraph(shared_para_1)
    doc2.add_paragraph(shared_para_2)
    doc2.add_paragraph("Appendix Note: Additional audit guidelines for third-party verifiers.")
    p2 = os.path.join(output_dir, "13_document_revised.docx")
    doc2.save(p2)
    print(f"[OK] Generated: {p2}")

    txt_path = os.path.join(output_dir, "14_document_notes.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(
            "VERITY Plain Text Provenance Sample\n"
            + shared_para_1 + "\n"
            + shared_para_2 + "\n"
        )
    print(f"[OK] Generated: {txt_path}")


def generate_ai_vs_human_documents():
    """15, 16, 17 & 18. Generate AI-written vs Human-written PDF/DOCX/TXT samples."""
    import docx

    ai_essay = (
        "In the evolving digital landscape, artificial intelligence plays a crucial role in transforming "
        "how modern organizations process and verify information. Furthermore, it is important to note "
        "that automated systems provide a comprehensive overview of complex datasets across multiple domains. "
        "Moreover, these technological advancements serve as a testament to computational efficiency and scalability. "
        "Additionally, stakeholders must carefully balance innovation with ethical governance frameworks. "
        "Consequently, adopting transparent verification pipelines remains essential in today's digital ecosystem."
    )

    human_notes = (
        "Okay so I finally got the test server running after lunch, though my laptop fan sounded like a jet engine "
        "for two minutes straight. Turns out I had left an old terminal open on port 8000 from yesterday! "
        "Once I killed that process, everything booted right up. Still need to check why the third video clip "
        "had weird lighting around the corners—probably just my phone camera struggling indoors."
    )

    # 15. AI Essay PDF
    ai_pdf = os.path.join(output_dir, "15_ai_generated_essay.pdf")
    c = canvas.Canvas(ai_pdf, pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(72, 730, "The Role of Artificial Intelligence in Modern Organizations")
    c.setFont("Helvetica", 10)
    y = 700
    words = ai_essay.split()
    line = ""
    for w in words:
        if len(line) + len(w) + 1 > 85:
            c.drawString(72, y, line)
            y -= 16
            line = w
        else:
            line = f"{line} {w}".strip()
    if line:
        c.drawString(72, y, line)
    c.save()
    print(f"[OK] Generated: {ai_pdf}")

    # 16. AI Article DOCX
    ai_docx = os.path.join(output_dir, "16_ai_generated_article.docx")
    d = docx.Document()
    d.add_heading("Artificial Intelligence Governance Overview", level=1)
    d.add_paragraph(ai_essay)
    d.save(ai_docx)
    print(f"[OK] Generated: {ai_docx}")

    # 17. AI Sample TXT
    ai_txt = os.path.join(output_dir, "17_ai_generated_sample.txt")
    with open(ai_txt, "w", encoding="utf-8") as f:
        f.write(ai_essay + "\n")
    print(f"[OK] Generated: {ai_txt}")

    # 18. Human Notes TXT
    hu_txt = os.path.join(output_dir, "18_human_written_notes.txt")
    with open(hu_txt, "w", encoding="utf-8") as f:
        f.write(human_notes + "\n")
    print(f"[OK] Generated: {hu_txt}")


def main():
    print("=" * 70)
    print("        CREATING VERITY TESTING DATASET")
    print("=" * 70)
    base_img = generate_camera_photo()
    generate_synthetic_image()
    generate_sample_video()
    generate_whitepapers()
    generate_watermarked_and_matching_images(base_img)
    generate_ela_tampered_image(base_img)
    generate_lsb_stego_image(base_img)
    generate_video_variant()
    generate_docx_and_txt_samples()
    generate_ai_vs_human_documents()
    print("=" * 70)
    print(f"SUCCESS: All sample test files are ready in:\n  {output_dir}")
    print("=" * 70)


if __name__ == "__main__":
    main()
