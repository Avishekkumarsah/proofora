"""
VERITY Quantitative Evaluation Suite (PPT Slides 6, 12 & 15)
Measures Precision, Recall, Accuracy, False-Positive Rate (FPR), and Tamper-Detection Rate
across offline forensic signals, text stylometry, perceptual/semantic matching, Ed25519 signatures,
and blockchain Merkle commitments.
"""
import io
import os
import sys
import uuid
import numpy as np
from PIL import Image, PngImagePlugin

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "backend"))

from app.blockchain.service import blockchain_service, build_merkle_tree, verify_merkle_proof  # noqa: E402
from app.core.database import SessionLocal, init_db  # noqa: E402
from app.fingerprinting.engine import compute_phash, compute_text_semantic_similarity, hamming_distance  # noqa: E402
from app.forensics.image_analyzer import image_analyzer  # noqa: E402
from app.ml.text_detector import text_analyzer  # noqa: E402
from app.models.asset import AssetVersion  # noqa: E402
from app.models.user import User  # noqa: E402
from app.schemas.user import UserRegister  # noqa: E402
from app.services.asset_service import register_new_asset, verify_authorship_claim  # noqa: E402
from app.services.auth_service import register_user  # noqa: E402


def _metrics(tp: int, fp: int, tn: int, fn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    acc = (tp + tn) / max(1, tp + fp + tn + fn)
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "fpr": round(fpr, 4),
        "accuracy": round(acc, 4),
    }


def eval_image_forensics() -> dict:
    tp = fp = tn = fn = 0
    rng = np.random.default_rng(42)

    # 5 synthetic AI-like images (generator metadata / checkerboard FFT artifacts)
    for i in range(5):
        arr = rng.integers(30, 220, (192, 192, 3), dtype=np.uint8)
        arr[::2, ::2] = np.clip(arr[::2, ::2].astype(int) + 35, 0, 255).astype(np.uint8)
        buf = io.BytesIO()
        img = Image.fromarray(arr, "RGB")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("parameters", f"Steps: 28, Sampler: DPM++ 2M, Model: Flux_{i}")
        img.save(buf, "PNG", pnginfo=meta)
        res = image_analyzer.analyze(buf.getvalue(), f"gen_{i}.png", use_ml=False)
        if res.verdict == "AI-Generated":
            tp += 1
        else:
            fn += 1

    # 5 camera-like natural images with camera EXIF & rich natural noise
    for i in range(5):
        arr = rng.normal(128, 42, (256, 256, 3)).clip(0, 255).astype(np.uint8)
        img = Image.fromarray(arr, "RGB")
        exif = img.getexif()
        exif[271] = "Canon"
        exif[272] = "EOS R5"
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=92, exif=exif.tobytes())
        res = image_analyzer.analyze(buf.getvalue(), f"cam_{i}.jpg", use_ml=False)
        if res.verdict in ("Human", "Inconclusive"):
            tn += 1
        else:
            fp += 1

    return _metrics(tp, fp, tn, fn)


def eval_text_detection() -> dict:
    ai_samples = [
        (
            "In today's digital landscape, artificial intelligence plays a crucial role in transforming "
            "workflows across industries. Furthermore, it is important to note that automated tools "
            "provide a comprehensive overview of complex datasets. Moreover, these innovations serve as "
            "a testament to computational efficiency. Consequently, organizations foster innovation seamlessly."
        ),
        (
            "Additionally, it is worth noting that scalable frameworks play a pivotal role in modern "
            "enterprise ecosystems. On the other hand, stakeholders must leverage robust methodologies "
            "to bridge the gap in this rapidly evolving landscape. Ultimately, this holistic approach "
            "delivers actionable insights."
        ),
    ]
    human_samples = [
        (
            "I tried baking sourdough yesterday and completely forgot to turn down the oven! The crust "
            "got way too dark on the edges, though the inside still tasted great with butter. Next time "
            "I'll set a phone timer before I wander off."
        ),
        (
            "We drove up to Nandi Hills around 5:30 AM, freezing on the scooter, only to find thick fog "
            "blocking the sunrise. Honestly, the hot masala chai at the stall made the trip worth it anyway."
        ),
    ]
    tp = fp = tn = fn = 0
    for txt in ai_samples:
        r = text_analyzer.analyze(txt, use_ml=False)
        if r.verdict == "AI-Generated":
            tp += 1
        else:
            fn += 1
    for txt in human_samples:
        r = text_analyzer.analyze(txt, use_ml=False)
        if r.verdict in ("Human", "Inconclusive"):
            tn += 1
        else:
            fp += 1
    return _metrics(tp, fp, tn, fn)


def eval_copy_matching() -> dict:
    rng = np.random.default_rng(7)
    tp = fp = tn = fn = 0

    # Image compressed/resized reuse vs unrelated image
    with Image.open(os.path.join(ROOT, "sample_test_data", "07_exact_copy_for_reuse.png")) as img_base:
        img_resized = img_base.resize((192, 192), Image.Resampling.BILINEAR)
        d_same = hamming_distance(compute_phash(img_base), compute_phash(img_resized))
    with Image.open(os.path.join(ROOT, "sample_test_data", "02_ai_synthetic_artifact.png")) as img_unrelated:
        d_diff = hamming_distance(compute_phash(img_base), compute_phash(img_unrelated))
    if d_same <= 12:
        tp += 1
    else:
        fn += 1
    if d_diff > 12:
        tn += 1
    else:
        fp += 1

    # Paraphrased document semantic reuse vs unrelated doc
    doc_orig = "Digital provenance platforms combine cryptographic signatures with perceptual image hashing to verify media authorship."
    doc_para = "Media provenance systems use cryptographic signatures and perceptual image hashes for verifying content authorship."
    doc_unrel = "Fresh mango smoothie recipes require chilled yogurt, honey, and ripe Alphonso slices blended smooth."

    sim_para = compute_text_semantic_similarity(doc_orig, doc_para)
    sim_unrel = compute_text_semantic_similarity(doc_orig, doc_unrel)
    if sim_para >= 0.45:
        tp += 1
    else:
        fn += 1
    if sim_unrel < 0.45:
        tn += 1
    else:
        fp += 1

    return _metrics(tp, fp, tn, fn)


def eval_tamper_detection() -> dict:
    init_db()
    db = SessionLocal()
    detected = 0
    total = 3
    try:
        email = f"eval_{uuid.uuid4().hex[:8]}@verity.org"
        user = register_user(db, UserRegister(email=email, password="EvalPassword!123", display_name="Eval User"))

        arr = np.random.randint(40, 200, (128, 128, 3), dtype=np.uint8)
        buf = io.BytesIO()
        Image.fromarray(arr, "RGB").save(buf, "PNG")
        asset, _ = register_new_asset(db, user, "eval_asset.png", buf.getvalue())
        blockchain_service.anchor_merkle_batch(db, user.id)

        # 1. Tamper claim statement -> Ed25519 verify must fail
        claim = asset.claims[0]
        orig_stmt = claim.claim_statement
        claim.claim_statement = "TAMPERED STATEMENT"
        if not verify_authorship_claim(asset, claim, user.email):
            detected += 1
        claim.claim_statement = orig_stmt

        # 2. Tamper AssetVersion SHA-256 -> Blockchain verify must detect tamper
        ver = db.query(AssetVersion).filter(AssetVersion.asset_id == asset.id).first()
        orig_sha = ver.sha256
        ver.sha256 = "0" * 64
        db.commit()
        bc_res = blockchain_service.verify_commitment_independently(db, ver.blockchain_records[0].commitment)
        if not bc_res.verified:
            detected += 1
        ver.sha256 = orig_sha
        db.commit()

        # 3. Tamper Merkle leaf -> verify_merkle_proof must fail
        c1 = "0x" + "11" * 32
        c2 = "0x" + "22" * 32
        root, proofs = build_merkle_tree([c1, c2])
        if not verify_merkle_proof("0x" + "ff" * 32, proofs[c1], root):
            detected += 1

        # Cleanup temporary test records
        db.delete(asset)
        db.delete(user)
        db.commit()
    finally:
        db.close()

    return {"tamper_cases_tested": total, "tamper_detected": detected, "detection_rate": round(detected / total, 4)}


def main():
    img_m = eval_image_forensics()
    txt_m = eval_text_detection()
    cmp_m = eval_copy_matching()
    tmp_m = eval_tamper_detection()

    report = (
        "# VERITY Quantitative Evaluation Report\n\n"
        f"- **Image Forensics (Offline Signals)**: {img_m}\n"
        f"- **Text Stylometry (Offline Signals)**: {txt_m}\n"
        f"- **Copy & Paraphrase Matching (pHash + TF-IDF Semantic)**: {cmp_m}\n"
        f"- **Cryptographic & Blockchain Tamper Detection**: {tmp_m}\n"
    )
    out_path = os.path.join(ROOT, "docs", "evaluation-results.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)


if __name__ == "__main__":
    main()
