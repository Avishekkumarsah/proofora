import io
import re
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from PIL import Image
from scipy.fftpack import dct
from sqlalchemy.orm import Session
from app.models.asset import AssetVersion
from app.models.matching import FileFingerprint


# --- Image Perceptual Hashing ---

def compute_ahash(image: Image.Image, hash_size: int = 8) -> str:
    """Average hash (aHash). Fast frequency-independent hash."""
    img = image.convert("L").resize((hash_size, hash_size), Image.Resampling.LANCZOS)
    pixels = np.array(img.getdata(), dtype=np.float32)
    avg = pixels.mean()
    diff = pixels > avg
    # Convert bool array to hex string
    hex_str = "".join(f"{b:02x}" for b in np.packbits(diff))
    return hex_str


def compute_dhash(image: Image.Image, hash_size: int = 8) -> str:
    """Difference hash (dHash). Tracks horizontal gradients."""
    img = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = np.array(img, dtype=np.float32)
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
    pixels = np.array(img, dtype=np.float32)

    # 2D DCT
    dct_matrix = dct(dct(pixels, axis=0, norm="ortho"), axis=1, norm="ortho")
    # Low frequency 8x8 block (excluding DC coefficient at 0,0)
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
        return 64  # Max distance for 64-bit hash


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
    tokens = clean.split()
    return tokens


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


# --- Database Fingerprint Management ---

def compute_and_save_fingerprints(
    db: Session,
    version: AssetVersion,
    file_bytes: bytes,
    mime_type: str
) -> List[FileFingerprint]:
    """Compute and persist appropriate perceptual fingerprints for an asset version."""
    fingerprints = []

    if "image" in mime_type:
        try:
            image = Image.open(io.BytesIO(file_bytes))
            phash_val = compute_phash(image)
            dhash_val = compute_dhash(image)
            ahash_val = compute_ahash(image)

            fp_phash = FileFingerprint(
                asset_version_id=version.id,
                fingerprint_type="phash",
                fingerprint_value=phash_val,
                algorithm_version="1.0.0"
            )
            fp_dhash = FileFingerprint(
                asset_version_id=version.id,
                fingerprint_type="dhash",
                fingerprint_value=dhash_val,
                algorithm_version="1.0.0"
            )
            fp_ahash = FileFingerprint(
                asset_version_id=version.id,
                fingerprint_type="ahash",
                fingerprint_value=ahash_val,
                algorithm_version="1.0.0"
            )
            db.add_all([fp_phash, fp_dhash, fp_ahash])
            fingerprints.extend([fp_phash, fp_dhash, fp_ahash])
        except Exception:
            pass

    elif "document" in mime_type or "pdf" in mime_type or "text" in mime_type:
        try:
            text = extract_text_from_bytes(file_bytes, mime_type)
            if text:
                tokens = normalize_text(text)
                ngrams = generate_ngrams(tokens, n=5)
                # Store sample of top shingles (first 100) as fingerprint
                shingles_sample = list(ngrams)[:100]
                import json
                fp_doc = FileFingerprint(
                    asset_version_id=version.id,
                    fingerprint_type="text_ngram",
                    fingerprint_value=json.dumps({"token_count": len(tokens), "shingles": shingles_sample}),
                    algorithm_version="1.0.0"
                )
                db.add(fp_doc)
                fingerprints.append(fp_doc)
        except Exception:
            pass

    db.flush()
    return fingerprints

