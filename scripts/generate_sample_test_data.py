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


def main():
    print("=" * 70)
    print("        CREATING VERITY TESTING DATASET")
    print("=" * 70)
    base_img = generate_camera_photo()
    generate_synthetic_image()
    generate_sample_video()
    generate_whitepapers()
    generate_watermarked_and_matching_images(base_img)
    print("=" * 70)
    print(f"SUCCESS: All sample test files are ready in:\n  {output_dir}")
    print("=" * 70)


if __name__ == "__main__":
    main()
