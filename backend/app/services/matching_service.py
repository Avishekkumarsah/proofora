import io
import hashlib
import json
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from PIL import Image
from app.core.config import settings
from app.models.user import User
from app.models.asset import Asset, AssetVersion
from app.models.matching import FileFingerprint, MatchEvent
from app.schemas.matching import ReuseCheckResult, MatchItemResult
from app.fingerprinting.engine import (
    compute_phash,
    compute_dhash,
    hamming_distance,
    extract_text_from_bytes,
    normalize_text,
    generate_ngrams,
    compute_jaccard_similarity
)


class ContentMatchingService:
    def check_file_reuse(
        self,
        db: Session,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        threshold: float = 0.70
    ) -> ReuseCheckResult:
        """
        Check an uploaded file against all registered assets for:
        1. Exact SHA-256 match.
        2. Approximate perceptual hash match (images).
        3. Document n-gram overlap (documents).
        """
        query_sha256 = hashlib.sha256(file_bytes).hexdigest()
        matches: List[MatchItemResult] = []

        # 1. Exact SHA-256 Matching
        exact_versions = db.query(AssetVersion).filter(AssetVersion.sha256 == query_sha256).all()
        for ev in exact_versions:
            asset = ev.asset
            owner = db.query(User).filter(User.id == asset.owner_id).first()
            owner_email = owner.email if owner else "Unknown"

            matches.append(MatchItemResult(
                matching_asset_id=asset.id,
                matching_asset_uuid=asset.asset_uuid,
                matching_version_number=ev.version_number,
                match_type="exact_sha256",
                similarity_score=1.0,
                matching_technique="Cryptographic SHA-256 Exact Digest",
                matched_regions=["Full file binary bit-level exact match"],
                evidence={"sha256": query_sha256, "match": "identical"},
                registered_at=ev.created_at,
                registering_account=owner_email,
                known_limitations=["Exact matching will fail if a single metadata tag or byte is altered."]
            ))

        # 2. Approximate Image Perceptual Matching
        if "image" in mime_type:
            try:
                img = Image.open(io.BytesIO(file_bytes))
                query_phash = compute_phash(img)

                # Query all image perceptual fingerprints
                fps = (
                    db.query(FileFingerprint)
                    .filter(FileFingerprint.fingerprint_type == "phash")
                    .all()
                )

                for fp in fps:
                    dist = hamming_distance(query_phash, fp.fingerprint_value)
                    # Convert distance (0-64) to similarity score (1.0 - 0.0)
                    sim_score = round(max(0.0, 1.0 - (dist / 40.0)), 3)

                    if dist <= settings.PERCEPTUAL_HASH_HAMMING_THRESHOLD or sim_score >= threshold:
                        # Avoid duplicating exact match
                        if any(m.matching_asset_id == fp.version.asset_id for m in matches if m.match_type == "exact_sha256"):
                            continue

                        asset = fp.version.asset
                        owner = db.query(User).filter(User.id == asset.owner_id).first()
                        owner_email = owner.email if owner else "Unknown"

                        matches.append(MatchItemResult(
                            matching_asset_id=asset.id,
                            matching_asset_uuid=asset.asset_uuid,
                            matching_version_number=fp.version.version_number,
                            match_type="perceptual_hash",
                            similarity_score=sim_score,
                            matching_technique=f"DCT Perceptual Hash (Hamming distance: {dist}/64)",
                            matched_regions=["Structural visual luminance frequencies aligned"],
                            evidence={
                                "hamming_distance": dist,
                                "query_phash": query_phash,
                                "candidate_phash": fp.fingerprint_value
                            },
                            registered_at=fp.version.created_at,
                            registering_account=owner_email,
                            known_limitations=[
                                "Perceptual hashing measures visual layout; heavy cropping or rotation can degrade match confidence."
                            ]
                        ))
            except Exception:
                pass

        # 3. Document N-gram Matching
        elif "document" in mime_type or "pdf" in mime_type or "text" in mime_type:
            try:
                text = extract_text_from_bytes(file_bytes, mime_type)
                if text:
                    query_tokens = normalize_text(text)
                    query_ngrams = generate_ngrams(query_tokens, n=5)

                    doc_fps = (
                        db.query(FileFingerprint)
                        .filter(FileFingerprint.fingerprint_type == "text_ngram")
                        .all()
                    )

                    for fp in doc_fps:
                        fp_data = json.loads(fp.fingerprint_value)
                        stored_shingles = set(fp_data.get("shingles", []))

                        jaccard = compute_jaccard_similarity(query_ngrams, stored_shingles)
                        if jaccard >= threshold or (len(query_tokens) > 20 and jaccard >= 0.35):
                            if any(m.matching_asset_id == fp.version.asset_id for m in matches if m.match_type == "exact_sha256"):
                                continue

                            asset = fp.version.asset
                            owner = db.query(User).filter(User.id == asset.owner_id).first()
                            owner_email = owner.email if owner else "Unknown"

                            matches.append(MatchItemResult(
                                matching_asset_id=asset.id,
                                matching_asset_uuid=asset.asset_uuid,
                                matching_version_number=fp.version.version_number,
                                match_type="document_overlap",
                                similarity_score=round(jaccard, 3),
                                matching_technique="5-Gram Shingle Jaccard Similarity",
                                matched_regions=[f"Overlapping text passages (Jaccard coefficient: {jaccard:.2f})"],
                                evidence={
                                    "jaccard_similarity": round(jaccard, 4),
                                    "query_token_count": len(query_tokens),
                                    "candidate_token_count": fp_data.get("token_count", 0)
                                },
                                registered_at=fp.version.created_at,
                                registering_account=owner_email,
                                known_limitations=[
                                    "Text shingling measures lexical overlap; synonyms or paraphrasing are not recognized as exact n-grams."
                                ]
                            ))
            except Exception:
                pass

        # Sort matches by similarity score descending
        matches.sort(key=lambda x: x.similarity_score, reverse=True)

        return ReuseCheckResult(
            query_sha256=query_sha256,
            is_exact_match=any(m.match_type == "exact_sha256" for m in matches),
            total_candidates_found=len(matches),
            matches=matches
        )

    def compare_two_files(
        self,
        file_a_bytes: bytes,
        filename_a: str,
        mime_a: str,
        file_b_bytes: bytes,
        filename_b: str,
        mime_b: str
    ) -> Dict[str, Any]:
        """Direct side-by-side comparison of two files."""
        hash_a = hashlib.sha256(file_a_bytes).hexdigest()
        hash_b = hashlib.sha256(file_b_bytes).hexdigest()

        is_exact = (hash_a == hash_b)

        comparison_data: Dict[str, Any] = {
            "file_a": {"filename": filename_a, "sha256": hash_a, "size": len(file_a_bytes)},
            "file_b": {"filename": filename_b, "sha256": hash_b, "size": len(file_b_bytes)},
            "exact_binary_match": is_exact,
            "similarity_score": 1.0 if is_exact else 0.0,
            "comparison_technique": "Exact SHA-256",
            "findings": []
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
                    "phash_b": phash_b
                }
                if dist <= 10:
                    comparison_data["findings"].append(f"Strong visual perceptual similarity detected (Hamming distance {dist}/64).")
                else:
                    comparison_data["findings"].append(f"Distinct visual content (Hamming distance {dist}/64).")
            except Exception as e:
                comparison_data["findings"].append(f"Image comparison error: {str(e)}")

        elif ("document" in mime_a or "pdf" in mime_a or "text" in mime_a) and \
             ("document" in mime_b or "pdf" in mime_b or "text" in mime_b):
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
                    "tokens_b_count": len(tokens_b)
                }
                if jaccard > 0.6:
                    comparison_data["findings"].append(f"Substantial lexical passage overlap detected ({jaccard * 100:.1f}%).")
                else:
                    comparison_data["findings"].append(f"Low textual overlap ({jaccard * 100:.1f}%).")
            except Exception as e:
                comparison_data["findings"].append(f"Document comparison error: {str(e)}")

        return comparison_data


matching_service = ContentMatchingService()

