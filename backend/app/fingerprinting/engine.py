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


def compute_text_semantic_similarity(text_a: str, text_b: str) -> float:
    """
    Compute hybrid semantic + lexical cosine similarity between two documents.
    Uses MiniLM sentence embeddings if available, falling back to TF-IDF word
    (1-2 gram) + subword character n-gram cosine similarity via scikit-learn.
    """
    clean_a = (text_a or "").strip()
    clean_b = (text_b or "").strip()
    if not clean_a or not clean_b:
        return 0.0

    # Optional dense transformer embedding if installed
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
        import numpy as _np

        model = SentenceTransformer("all-MiniLM-L6-v2")
        vecs = model.encode([clean_a[:6000], clean_b[:6000]], normalize_embeddings=True)
        sim = float(_np.dot(vecs[0], vecs[1]))
        return round(max(0.0, min(1.0, sim)), 4)
    except Exception:
        pass

    # Offline TF-IDF stemmed-word + character-wb hybrid cosine similarity
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        def _stem_text(raw: str) -> str:
            toks = normalize_text(raw)
            stemmed = []
            for t in toks:
                for suf in ("ations", "ation", "ments", "ment", "ying", "ing", "ied", "ies", "es", "ed", "ly", "s"):
                    if len(t) > len(suf) + 3 and t.endswith(suf):
                        t = t[: -len(suf)]
                        break
                stemmed.append(t)
            return " ".join(stemmed)

        stem_a = _stem_text(clean_a)
        stem_b = _stem_text(clean_b)

        word_vec = TfidfVectorizer(ngram_range=(1, 1), stop_words="english")
        w_mat = word_vec.fit_transform([stem_a, stem_b])
        word_sim = float(cosine_similarity(w_mat[0:1], w_mat[1:2])[0][0])

        char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        c_mat = char_vec.fit_transform([clean_a.lower(), clean_b.lower()])
        char_sim = float(cosine_similarity(c_mat[0:1], c_mat[1:2])[0][0])

        return round(max(0.0, min(1.0, max(word_sim, 0.55 * word_sim + 0.45 * char_sim))), 4)
    except Exception:
        toks_a = set(normalize_text(clean_a))
        toks_b = set(normalize_text(clean_b))
        return round(compute_jaccard_similarity(toks_a, toks_b), 4)


def compute_and_save_fingerprints(
    db,
    version,
    file_bytes: bytes,
    mime_type: str,
) -> list:
    """Compute and persist SHA-independent perceptual/textual fingerprints for an asset version."""
    import json
    from app.models.matching import FileFingerprint

    fingerprints: list = []

    if "image" in mime_type:
        try:
            image = Image.open(io.BytesIO(file_bytes))
            for fp_type, val in (
                ("phash", compute_phash(image)),
                ("dhash", compute_dhash(image)),
                ("ahash", compute_ahash(image)),
            ):
                fp = FileFingerprint(
                    asset_version_id=version.id,
                    fingerprint_type=fp_type,
                    fingerprint_value=val,
                    algorithm_version="2.0.0",
                )
                db.add(fp)
                fingerprints.append(fp)
        except Exception:
            pass

    elif "video" in mime_type:
        try:
            kfs = compute_video_keyframe_phashes(file_bytes, max_frames=6)
            if kfs:
                fp_vid = FileFingerprint(
                    asset_version_id=version.id,
                    fingerprint_type="video_keyframes",
                    fingerprint_value=json.dumps({"phashes": kfs}),
                    algorithm_version="2.0.0",
                )
                db.add(fp_vid)
                fingerprints.append(fp_vid)
        except Exception:
            pass

    elif any(k in mime_type for k in ("document", "pdf", "text", "wordprocessingml")):
        try:
            text = extract_text_from_bytes(file_bytes, mime_type)
            if text:
                tokens = normalize_text(text)
                ngrams = generate_ngrams(tokens, n=5)
                fp_doc = FileFingerprint(
                    asset_version_id=version.id,
                    fingerprint_type="text_ngram",
                    fingerprint_value=json.dumps({
                        "token_count": len(tokens),
                        "shingles": list(ngrams)[:200],
                        "excerpt": text[:12000],
                    }),
                    algorithm_version="2.0.0",
                )
                db.add(fp_doc)
                fingerprints.append(fp_doc)
        except Exception:
            pass

    db.flush()
    return fingerprints
