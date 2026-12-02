import io
import os
import re
import subprocess
import tempfile
from typing import List
import numpy as np
from PIL import Image
from scipy.fftpack import dct


# --- Image Perceptual Hashing ---

def compute_ahash(image: Image.Image, hash_size: int = 8) -> str:
    """Average hash (aHash). Fast frequency-independent hash."""
    img = image.convert("L").resize((hash_size, hash_size), Image.Resampling.LANCZOS)
    pixels = np.asarray(img, dtype=np.float32).flatten()
    avg = pixels.mean()
    diff = pixels > avg
    hex_str = "".join(f"{b:02x}" for b in np.packbits(diff))
    return hex_str


def compute_dhash(image: Image.Image, hash_size: int = 8) -> str:
    """Difference hash (dHash). Tracks horizontal gradients."""
    img = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = np.asarray(img, dtype=np.float32)
    diff = pixels[:, 1:] > pixels[:, :-1]
    hex_str = "".join(f"{b:02x}" for b in np.packbits(diff.flatten()))
    return hex_str


def compute_phash(image: Image.Image, hash_size: int = 8, highfreq_factor: int = 4) -> str:
    """
    Perceptual hash (pHash) using 2D Discrete Cosine Transform (DCT).
    Robust against scaling, mild cropping, contrast adjustments, and compression.
    """
    img_size = hash_size * highfreq_factor
    img = image.convert("L").resize((img_size, img_size), Image.Resampling.LANCZOS)
    pixels = np.asarray(img, dtype=np.float32)

    dct_matrix = dct(dct(pixels, axis=0, norm="ortho"), axis=1, norm="ortho")
    low_freq = dct_matrix[:hash_size, :hash_size]
    med = np.median(low_freq[1:, 1:])  # exclude DC term
    diff = low_freq > med
    hex_str = "".join(f"{b:02x}" for b in np.packbits(diff.flatten()))
    return hex_str


def hamming_distance(hex1: str, hex2: str) -> int:
    """Calculate bit-level Hamming distance between two hex strings."""
    try:
        val1 = int(hex1, 16)
        val2 = int(hex2, 16)
        xor = val1 ^ val2
        return bin(xor).count("1")
    except Exception:
        return 64


# --- Video Keyframe Perceptual Hashing ---

def compute_video_keyframe_phashes(video_bytes: bytes, max_frames: int = 6) -> List[str]:
    """Sample periodic keyframes from video bytes via FFmpeg and compute pHashes."""
    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return []

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp.write(video_bytes)
        tmp_video = tmp.name

    temp_dir = tempfile.mkdtemp(prefix="verity_vfp_")
    phashes: List[str] = []
    try:
        output_pattern = os.path.join(temp_dir, "kf_%04d.jpg")
        cmd = [
            ffmpeg_exe, "-y", "-i", tmp_video,
            "-vf", "fps=1",
            "-vframes", str(max_frames),
            "-q:v", "2",
            output_pattern,
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for fname in sorted(f for f in os.listdir(temp_dir) if f.endswith(".jpg")):
            fpath = os.path.join(temp_dir, fname)
            try:
                with Image.open(fpath) as img:
                    phashes.append(compute_phash(img))
            finally:
                try:
                    os.remove(fpath)
                except Exception:
                    pass
    except Exception:
        pass
    finally:
        try:
            os.remove(tmp_video)
        except Exception:
            pass
        try:
            os.rmdir(temp_dir)
        except Exception:
            pass
    return phashes


# --- Document Text Fingerprinting & N-Grams ---

def extract_text_from_bytes(file_bytes: bytes, mime_type: str) -> str:
    """Extract raw text from PDF, DOCX, or TXT."""
    text = ""
    if "pdf" in mime_type:
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception:
            pass
    elif "wordprocessingml" in mime_type or "docx" in mime_type:
        try:
            import docx
            doc = docx.Document(io.BytesIO(file_bytes))
            for p in doc.paragraphs:
                text += p.text + "\n"
        except Exception:
            pass
    elif "text" in mime_type:
        try:
            text = file_bytes.decode("utf-8", errors="ignore")
        except Exception:
            pass
    return text.strip()


def normalize_text(text: str) -> List[str]:
    """Tokenize and normalize text for similarity comparison."""
    clean = re.sub(r"[^\w\s]", "", text.lower())
    return clean.split()


def generate_ngrams(tokens: List[str], n: int = 5) -> set:
    """Generate n-gram shingles from token list."""
    if len(tokens) < n:
        return set([" ".join(tokens)])
    return set(" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1))


def compute_jaccard_similarity(set_a: set, set_b: set) -> float:
    """Compute Jaccard similarity coefficient between two sets."""
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))
    return float(intersection) / float(union) if union > 0 else 0.0
