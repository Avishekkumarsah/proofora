import io
import hashlib
from typing import Dict, Any
from PIL import Image
from app.fingerprinting.engine import (
    compute_phash,
    compute_video_keyframe_phashes,
    hamming_distance,
    extract_text_from_bytes,
    normalize_text,
    generate_ngrams,
    compute_jaccard_similarity,
)


class ContentMatchingService:
    def compare_two_files(
        self,
        file_a_bytes: bytes,
        filename_a: str,
        mime_a: str,
        file_b_bytes: bytes,
        filename_b: str,
        mime_b: str,
    ) -> Dict[str, Any]:
        """Direct side-by-side comparison of two uploaded files (image, video, or document)."""
        hash_a = hashlib.sha256(file_a_bytes).hexdigest()
        hash_b = hashlib.sha256(file_b_bytes).hexdigest()
        is_exact = hash_a == hash_b

        comparison_data: Dict[str, Any] = {
            "file_a": {"filename": filename_a, "sha256": hash_a, "size": len(file_a_bytes)},
            "file_b": {"filename": filename_b, "sha256": hash_b, "size": len(file_b_bytes)},
            "exact_binary_match": is_exact,
            "similarity_score": 1.0 if is_exact else 0.0,
            "comparison_technique": "Exact SHA-256",
            "findings": [],
        }

        if is_exact:
            comparison_data["findings"].append("Files are bit-for-bit cryptographically identical.")
            return comparison_data

        if "image" in mime_a and "image" in mime_b:
            try:
                img_a = Image.open(io.BytesIO(file_a_bytes))
                img_b = Image.open(io.BytesIO(file_b_bytes))
                phash_a = compute_phash(img_a)
                phash_b = compute_phash(img_b)
                dist = hamming_distance(phash_a, phash_b)
                score = round(max(0.0, 1.0 - (dist / 40.0)), 3)

                comparison_data["similarity_score"] = score
                comparison_data["comparison_technique"] = "Perceptual DCT Hashing (pHash)"
                comparison_data["evidence"] = {
                    "hamming_distance": dist,
                    "phash_a": phash_a,
                    "phash_b": phash_b,
                }
                if dist <= 10:
                    comparison_data["findings"].append(
                        f"Strong visual perceptual similarity detected (Hamming distance {dist}/64)."
                    )
                else:
                    comparison_data["findings"].append(
                        f"Distinct visual content (Hamming distance {dist}/64)."
                    )
            except Exception as exc:
                comparison_data["findings"].append(f"Image comparison error: {str(exc)}")

        elif "video" in mime_a and "video" in mime_b:
            try:
                kfs_a = compute_video_keyframe_phashes(file_a_bytes, max_frames=6)
                kfs_b = compute_video_keyframe_phashes(file_b_bytes, max_frames=6)
                if kfs_a and kfs_b:
                    sims = [
                        max(0.0, 1.0 - (min(hamming_distance(qa, qb) for qb in kfs_b) / 40.0))
                        for qa in kfs_a
                    ]
                    score = round(sum(sims) / len(sims), 3)
                    comparison_data["similarity_score"] = score
                    comparison_data["comparison_technique"] = "Video Keyframe Perceptual Hash Comparison"
                    comparison_data["evidence"] = {"frames_a": len(kfs_a), "frames_b": len(kfs_b)}
                    comparison_data["findings"].append(
                        f"Keyframe visual similarity across sampled frames: {score * 100:.1f}%."
                    )
            except Exception as exc:
                comparison_data["findings"].append(f"Video comparison error: {str(exc)}")

        elif ("document" in mime_a or "pdf" in mime_a or "text" in mime_a or "wordprocessingml" in mime_a) and (
            "document" in mime_b or "pdf" in mime_b or "text" in mime_b or "wordprocessingml" in mime_b
        ):
            try:
                text_a = extract_text_from_bytes(file_a_bytes, mime_a)
                text_b = extract_text_from_bytes(file_b_bytes, mime_b)
                tokens_a = normalize_text(text_a)
                tokens_b = normalize_text(text_b)
                ngrams_a = generate_ngrams(tokens_a, n=5)
                ngrams_b = generate_ngrams(tokens_b, n=5)
                jaccard = compute_jaccard_similarity(ngrams_a, ngrams_b)

                comparison_data["similarity_score"] = round(jaccard, 3)
                comparison_data["comparison_technique"] = "Document N-Gram Jaccard Similarity"
                comparison_data["evidence"] = {
                    "jaccard_similarity": round(jaccard, 4),
                    "tokens_a_count": len(tokens_a),
                    "tokens_b_count": len(tokens_b),
                }
                if jaccard > 0.6:
                    comparison_data["findings"].append(
                        f"Substantial lexical passage overlap detected ({jaccard * 100:.1f}%)."
                    )
                else:
                    comparison_data["findings"].append(
                        f"Low textual overlap ({jaccard * 100:.1f}%)."
                    )
            except Exception as exc:
                comparison_data["findings"].append(f"Document comparison error: {str(exc)}")

        return comparison_data


matching_service = ContentMatchingService()
