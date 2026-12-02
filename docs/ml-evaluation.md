# VERITY - Forensics & ML Evaluation

## 1. Methodology & Signal Processing
VERITY adopts a multi-stage forensic evaluation pipeline combining:
1. **2D FFT Frequency Domain Analysis**: Generative models (e.g. Diffusion, GANs) frequently exhibit high-frequency spectral roll-offs or periodic grid artifacts due to transposed convolution upsamplers. Radial power spectrum analysis measures high-to-low spectral energy ratios.
2. **Error Level Analysis (ELA)**: Recompresses images at a standardized JPEG quality factor (90%) and calculates difference variance across 16x16 blocks. Tampered or spliced regions present mismatched compression histories.
3. **EXIF Metadata Integrity**: Inspects software tags, camera make/model signatures, and missing metadata indicators.

## 2. Verdict Calibration & Honest Boundaries
VERITY enforces calibrated category verdicts:
- **Likely AI-generated**: High-frequency roll-off combined with periodic spectral grid peaks.
- **Possible manipulation**: High localized variance in compression error levels.
- **No strong indicators detected**: Natural camera distribution observed.
- **Inconclusive**: Insufficient or conflicting signal resolution.

### Fundamental Principle
The absence of suspicious indicators is **never** presented as definitive proof of authenticity. Heavy social media re-compression, screenshotting, or format transformations can alter high frequencies and disguise or induce artifacts.

