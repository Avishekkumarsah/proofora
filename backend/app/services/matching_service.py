import hashlib
import io
import json
from typing import Any, Dict, List
from PIL import Image
from sqlalchemy.orm import Session
from app.core.config import settings
from app.fingerprinting.engine import (
    compute_jaccard_similarity,
    compute_phash,
    compute_text_semantic_similarity,
    compute_video_keyframe_phashes,
    extract_text_from_bytes,
    generate_ngrams,
    hamming_distance,
    normalize_text,
)
from app.models.asset import AssetVersion
from app.models.matching import FileFingerprint
from app.models.user import User
from app.schemas.matching import MatchItemResult, ReuseCheckResult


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
                semantic = compute_text_semantic_similarity(text_a, text_b)
                combined = round(max(jaccard, 0.35 * jaccard + 0.65 * semantic), 3)

                comparison_data["similarity_score"] = combined
                comparison_data["comparison_technique"] = "Hybrid Document N-Gram Jaccard + TF-IDF Semantic Similarity"
                comparison_data["evidence"] = {
                    "jaccard_similarity": round(jaccard, 4),
                    "semantic_similarity": round(semantic, 4),
                    "tokens_a_count": len(tokens_a),
                    "tokens_b_count": len(tokens_b),
                }
                if combined >= 0.55:
                    comparison_data["findings"].append(
                        f"Substantial lexical/semantic passage overlap detected ({combined * 100:.1f}%, semantic {semantic * 100:.1f}%)."
                    )
                else:
                    comparison_data["findings"].append(
                        f"Low textual/semantic overlap ({combined * 100:.1f}%)."
                    )
            except Exception as exc:
                comparison_data["findings"].append(f"Document comparison error: {str(exc)}")

        return comparison_data

    def check_file_reuse(
        self,
        db: Session,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        threshold: float = 0.45,
    ) -> ReuseCheckResult:
        """
        Search all registered VERITY assets for exact SHA-256 duplicates or
        approximate/edited/reworded copies (image pHash, video keyframes, document n-gram + semantic).
        """
        query_sha256 = hashlib.sha256(file_bytes).hexdigest()
        matches: List[MatchItemResult] = []
        seen_asset_ids = set()

        # 1. Exact SHA-256 Match across registered AssetVersions
        exact_versions = db.query(AssetVersion).filter(AssetVersion.sha256 == query_sha256).all()
        for ev in exact_versions:
            asset = ev.asset
            owner = db.query(User).filter(User.id == asset.owner_id).first()
            seen_asset_ids.add(asset.id)
            matches.append(
                MatchItemResult(
                    matching_asset_id=asset.id,
                    matching_asset_uuid=asset.asset_uuid,
                    matching_filename=asset.filename,
                    matching_version_number=ev.version_number,
                    match_type="exact_sha256",
                    similarity_score=1.0,
                    matching_technique="Cryptographic SHA-256 Exact Digest",
                    matched_regions=["Bit-for-bit identical binary digest"],
                    evidence={"sha256": query_sha256},
                    registered_at=ev.created_at,
                    registering_account=owner.email if owner else "Unknown",
                    known_limitations=["Exact SHA-256 matching breaks on even 1-byte re-encoding or cropping."],
                )
            )

        # 2. Image Perceptual Hash (pHash) search
        if "image" in mime_type:
            try:
                img = Image.open(io.BytesIO(file_bytes))
                query_phash = compute_phash(img)
                fps = db.query(FileFingerprint).filter(FileFingerprint.fingerprint_type == "phash").all()
                for fp in fps:
                    asset = fp.version.asset
                    if asset.id in seen_asset_ids:
                        continue
                    dist = hamming_distance(query_phash, fp.fingerprint_value)
                    sim_score = round(max(0.0, 1.0 - (dist / 40.0)), 3)
                    if dist <= settings.PERCEPTUAL_HASH_HAMMING_THRESHOLD or sim_score >= max(threshold, 0.70):
                        owner = db.query(User).filter(User.id == asset.owner_id).first()
                        seen_asset_ids.add(asset.id)
                        matches.append(
                            MatchItemResult(
                                matching_asset_id=asset.id,
                                matching_asset_uuid=asset.asset_uuid,
                                matching_filename=asset.filename,
                                matching_version_number=fp.version.version_number,
                                match_type="perceptual_hash",
                                similarity_score=sim_score,
                                matching_technique=f"DCT Perceptual Hash (Hamming distance: {dist}/64)",
                                matched_regions=["Visual luminance structure aligned despite scaling/compression/edits"],
                                evidence={
                                    "hamming_distance": dist,
                                    "query_phash": query_phash,
                                    "candidate_phash": fp.fingerprint_value,
                                },
                                registered_at=fp.version.created_at,
                                registering_account=owner.email if owner else "Unknown",
                                known_limitations=[
                                    "Perceptual hashing tolerates scaling, recompression, and mild crops; extreme rotation (>30°) lowers recall."
                                ],
                            )
                        )
            except Exception:
                pass

        # 3. Video Keyframe pHash search
        elif "video" in mime_type:
            try:
                q_kfs = compute_video_keyframe_phashes(file_bytes, max_frames=6)
                if q_kfs:
                    fps = db.query(FileFingerprint).filter(FileFingerprint.fingerprint_type == "video_keyframes").all()
                    for fp in fps:
                        asset = fp.version.asset
                        if asset.id in seen_asset_ids:
                            continue
                        data = json.loads(fp.fingerprint_value)
                        cand_kfs = data.get("phashes", [])
                        if not cand_kfs:
                            continue
                        sims = [
                            max(0.0, 1.0 - (min(hamming_distance(qa, qb) for qb in cand_kfs) / 40.0))
                            for qa in q_kfs
                        ]
                        sim_score = round(sum(sims) / len(sims), 3)
                        if sim_score >= max(threshold, 0.70):
                            owner = db.query(User).filter(User.id == asset.owner_id).first()
                            seen_asset_ids.add(asset.id)
                            matches.append(
                                MatchItemResult(
                                    matching_asset_id=asset.id,
                                    matching_asset_uuid=asset.asset_uuid,
                                    matching_filename=asset.filename,
                                    matching_version_number=fp.version.version_number,
                                    match_type="video_frame_match",
                                    similarity_score=sim_score,
                                    matching_technique="Video Keyframe DCT pHash Sequence",
                                    matched_regions=["Sampled keyframes visually match registered video"],
                                    evidence={"frames_compared": len(q_kfs)},
                                    registered_at=fp.version.created_at,
                                    registering_account=owner.email if owner else "Unknown",
                                    known_limitations=["Keyframe hashing samples periodic frames and may miss brief splices."],
                                )
                            )
            except Exception:
                pass

        # 4. Document Lexical + Semantic Similarity search
        elif any(k in mime_type for k in ("document", "pdf", "text", "wordprocessingml")):
            try:
                query_text = extract_text_from_bytes(file_bytes, mime_type)
                if query_text:
                    q_tokens = normalize_text(query_text)
                    q_ngrams = generate_ngrams(q_tokens, n=5)
                    fps = db.query(FileFingerprint).filter(FileFingerprint.fingerprint_type == "text_ngram").all()
                    for fp in fps:
                        asset = fp.version.asset
                        if asset.id in seen_asset_ids:
                            continue
                        data = json.loads(fp.fingerprint_value)
                        cand_shingles = set(data.get("shingles", []))
                        cand_excerpt = data.get("excerpt", "")
                        jaccard = compute_jaccard_similarity(q_ngrams, cand_shingles)
                        semantic = compute_text_semantic_similarity(query_text, cand_excerpt) if cand_excerpt else 0.0
                        combined = round(max(jaccard, 0.35 * jaccard + 0.65 * semantic), 3)
                        if combined >= threshold:
                            owner = db.query(User).filter(User.id == asset.owner_id).first()
                            seen_asset_ids.add(asset.id)
                            m_type = (
                                "document_lexical_overlap"
                                if jaccard >= semantic
                                else "document_semantic_similarity"
                            )
                            matches.append(
                                MatchItemResult(
                                    matching_asset_id=asset.id,
                                    matching_asset_uuid=asset.asset_uuid,
                                    matching_filename=asset.filename,
                                    matching_version_number=fp.version.version_number,
                                    match_type=m_type,
                                    similarity_score=combined,
                                    matching_technique="Hybrid 5-Gram Jaccard + TF-IDF Semantic Cosine Similarity",
                                    matched_regions=["Lexical / paraphrased passage overlap detected"],
                                    evidence={
                                        "jaccard_similarity": round(jaccard, 4),
                                        "semantic_similarity": round(semantic, 4),
                                    },
                                    registered_at=fp.version.created_at,
                                    registering_account=owner.email if owner else "Unknown",
                                    known_limitations=[
                                        "Semantic overlap flags possible reuse or shared terminology; human review is recommended."
                                    ],
                                )
                            )
            except Exception:
                pass

        matches.sort(key=lambda m: m.similarity_score, reverse=True)
        return ReuseCheckResult(
            query_sha256=query_sha256,
            is_exact_match=any(m.match_type == "exact_sha256" for m in matches),
            total_candidates_found=len(matches),
            matches=matches,
        )


matching_service = ContentMatchingService()
