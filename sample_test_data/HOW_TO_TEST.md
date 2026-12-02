# VERITY Testing Dataset & Testing Guide

This directory contains pre-generated sample files specifically designed to test every feature of the VERITY platform in your browser.

---

## 📂 Pre-Generated Files in `sample_test_data/`

| File Name | Format | Primary Purpose / Feature to Test |
| :--- | :---: | :--- |
| **`01_authentic_camera_photo.jpg`** | JPG | **AI Forensics**: Natural photo with Canon EOS R5 camera EXIF metadata (Make, Model, Lens, DateTime) |
| **`02_ai_synthetic_artifact.png`** | PNG | **AI Forensics**: Synthetic image with periodic frequency grid artifacts and 2D FFT roll-off |
| **`03_sample_test_video.mp4`** | MP4 | **Video Forensics**: Real 3-second MP4 test video to test temporal consistency & keyframe analysis |
| **`04_research_whitepaper.pdf`** | PDF | **Asset Registration**: Original academic whitepaper for digital provenance registration |
| **`05_modified_whitepaper_revision.pdf`** | PDF | **Document Reuse**: Modified revision to test text extraction & 5-gram Jaccard overlap detection |
| **`06_pre_watermarked_asset.png`** | PNG | **Watermarking**: Pre-embedded invisible 2D DCT watermark payload: `VERITY-WM-DEMO99` |
| **`07_exact_copy_for_reuse.png`** | PNG | **Reuse Detection**: Bit-level duplicate to test exact SHA-256 match |
| **`08_subtle_variant_for_phash.png`** | PNG | **Reuse Detection**: Color-shifted variant to test approximate perceptual pHash matching |

---

## 🔑 Login Accounts (Ready in Database)

You can log in at `http://localhost:5173/login`:

- **Administrator**: `admin@verity.org` / `VerityAdminPass2026!`
- **Researcher**: `researcher@verity.org` / `VerityResearchPass2026!`
- **Creator**: `creator@verity.org` / `VerityCreatorPass2026!`
- *(Or use your own registered account `24ug1bycs832@bmsit.in`)*

---

## 🧪 Testing Scenarios (Step-by-Step)

### Scenario 1: Test Video Forensics
1. Go to **AI Forensics** (`http://localhost:5173/forensics`).
2. Upload `03_sample_test_video.mp4`.
3. Click **Analyze Media**.
4. Observe the frame-by-frame analysis and calibrated verdict.
5. Click **Download Forensic PDF** to view the generated ReportLab audit report.

### Scenario 2: Test Image Forensics (Authentic vs Synthetic)
1. Go to **AI Forensics** (`http://localhost:5173/forensics`).
2. Upload `01_authentic_camera_photo.jpg`:
   - Inspect the EXIF table showing `Make: Canon`, `Model: Canon EOS R5`.
3. Upload `02_ai_synthetic_artifact.png`:
   - Inspect the 2D FFT spectral energy roll-off and checkerboard/grid anomaly scores.

### Scenario 3: Test Invisible Watermark Extraction
1. Go to **Protect Content** (`http://localhost:5173/protect`).
2. Switch to the **Extract Watermark** tab.
3. Upload `06_pre_watermarked_asset.png`.
4. Click **Extract Watermark**.
5. Expected recovered payload: **`VERITY-WM-DEMO99`** with CRC validation.

### Scenario 4: Test Exact & Approximate Content Reuse
1. Go to **Content Compare / Reuse** (`http://localhost:5173/compare`).
2. Upload `07_exact_copy_for_reuse.png` -> Identifies exact SHA-256 duplicate (100% similarity).
3. Upload `08_subtle_variant_for_phash.png` -> Identifies perceptual variant via DCT pHash.
4. Upload `05_modified_whitepaper_revision.pdf` -> Identifies matching passages via 5-gram Jaccard similarity.

### Scenario 5: Test Public Verification & Blockchain Lookup
1. Go to **Public Verification** (`http://localhost:5173/verify`).
2. Enter the pre-registered Asset UUID:
   - **`VERITY-ASSET-9A3DD22F`** (Photograph)
   - or **`VERITY-ASSET-78B38470`** (Document)
3. View the 360-degree verification result, showing the Ed25519 signature receipt and the linked EVM blockchain transaction commitment.

