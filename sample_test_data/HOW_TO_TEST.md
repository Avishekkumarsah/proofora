# VERITY AI Content Detector — Manual Testing Dataset

All sample files are inside `sample_test_data/`.

## 1. AI Detector (`http://localhost:5173/`)

### Tab 1: File Upload
- **Images**:
  - `01_authentic_camera_photo.jpg` -> Authentic camera photo (Canon EOS R5 EXIF)
  - `02_ai_synthetic_artifact.png` -> AI-generated synthetic image (`Likely AI-generated`)
  - `09_tampered_splice_ela.jpg` -> Manipulated/spliced image (`Possible manipulation` / ELA anomaly)
- **Videos**:
  - `03_sample_test_video.mp4` -> Real 3-second MP4 video frame-by-frame scan
  - `11_video_variant_for_matching.mp4` -> Adjusted video variant
- **Documents (PDF, DOCX, TXT)**:
  - `15_ai_generated_essay.pdf` -> AI-written PDF essay (`Likely AI-generated`)
  - `16_ai_generated_article.docx` -> AI-written Word document (`Likely AI-generated`)
  - `17_ai_generated_sample.txt` -> AI-written text file (`Likely AI-generated`)
  - `18_human_written_notes.txt` -> Human-written text file (`Likely Human-written`)

### Tab 2: Paste Text
- Paste contents of `17_ai_generated_sample.txt` (AI) or `18_human_written_notes.txt` (Human).

### Tab 3: URL
- Public image URL: `https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png`
- SSRF security test (must be blocked): `http://127.0.0.1:8000/health`

## 2. Compare Media (`http://localhost:5173/compare`)
- **Images**: `07_exact_copy_for_reuse.png` vs `08_subtle_variant_for_phash.png`
- **PDFs**: `04_research_whitepaper.pdf` vs `05_modified_whitepaper_revision.pdf`
- **DOCX**: `12_document_original.docx` vs `13_document_revised.docx`
- **Videos**: `03_sample_test_video.mp4` vs `11_video_variant_for_matching.mp4`

## 3. History & PDF Reports (`http://localhost:5173/reports`)
- View all completed AI scans, click **View** to re-open, or click **PDF** to download the Forensic Report.
