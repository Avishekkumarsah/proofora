import io
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
import cv2
import numpy as np
from PIL import Image, ImageChops, ExifTags
from app.schemas.forensics import (
    ImageForensicResult,
    MetadataAnalysisResult,
    ELAAnalysisResult,
    FrequencyAnalysisResult
)
from app.fingerprinting.engine import compute_phash
from app.ml.image_detector import pretrained_image_detector
from app.services.sightengine_client import sightengine_client

_AI_GENERATOR_KEYWORDS = (
    "midjourney",
    "stable diffusion",
    "stablediffusion",
    "comfyui",
    "automatic1111",
    "dall-e",
    "dalle",
    "openai",
    "chatgpt",
    "firefly",
    "imagen",
    "ideogram",
    "leonardo.ai",
    "flux",
    "dreamstudio",
    "novelai",
    "bing image creator",
)


class ImageForensicAnalyzer:
    def __init__(self):
        self.model_name = "VerityHybridAIDetector"
        self.model_version = "2.0.0"

    def _scan_generator_markers(self, image: Image.Image, file_bytes: bytes) -> List[str]:
        """Inspect PNG text chunks, XMP/EXIF strings, and C2PA markers for AI generator signatures."""
        markers: List[str] = []
        seen = set()

        # 1. PNG info dictionary (Automatic1111 'parameters', ComfyUI 'prompt'/'workflow', etc.)
        info = getattr(image, "info", {}) or {}
        for k, v in info.items():
            key_l = str(k).lower()
            val_s = str(v)
            val_l = val_s.lower()
            if key_l in ("parameters", "workflow", "prompt") and len(val_s) > 10:
                tag = f"Embedded AI generation chunk ('{k}')"
                if tag not in seen:
                    markers.append(tag)
                    seen.add(tag)
            for kw in _AI_GENERATOR_KEYWORDS:
                if kw in val_l or kw in key_l:
                    tag = f"Metadata references AI tool '{kw}' (field: {k})"
                    if tag not in seen:
                        markers.append(tag)
                        seen.add(tag)

        # 2. Scan first 64KB of raw header/XMP/APP segments for generator/C2PA strings
        head_text = file_bytes[:65536].decode("latin-1", errors="ignore").lower()
        for kw in _AI_GENERATOR_KEYWORDS:
            if kw in head_text:
                tag = f"Header/XMP signature contains '{kw}'"
                if tag not in seen:
                    markers.append(tag)
                    seen.add(tag)

        if "c2pa" in head_text or "trainedalgorithmicmedia" in head_text:
            tag = "C2PA provenance metadata present (check digital source type)"
            if "trainedalgorithmicmedia" in head_text:
                tag = "C2PA DigitalSourceType: trainedAlgorithmicMedia (AI-generated)"
            if tag not in seen:
                markers.append(tag)
                seen.add(tag)

        return markers

    def analyze_metadata(self, image: Image.Image, file_bytes: bytes = b"") -> MetadataAnalysisResult:
        """Extract and inspect EXIF, PNG info, and XMP metadata for camera origin or AI generator markers."""
        exif_present = False
        camera_make = None
        camera_model = None
        software = None
        datetime_original = None
        gps_info_present = False
        inconsistencies: List[str] = []
        suspicious_tags: List[str] = []

        try:
            raw_exif = image.getexif()
            if raw_exif and len(raw_exif) > 0:
                exif_present = True
                exif_dict = {
                    ExifTags.TAGS.get(k, str(k)): v
                    for k, v in raw_exif.items()
                }

                camera_make = str(exif_dict.get("Make", "")).strip() or None
                camera_model = str(exif_dict.get("Model", "")).strip() or None
                software = str(exif_dict.get("Software", "")).strip() or None
                datetime_original = str(exif_dict.get("DateTimeOriginal", exif_dict.get("DateTime", ""))).strip() or None

                if "GPSInfo" in exif_dict:
                    gps_info_present = True

                known_editors = ["photoshop", "gimp", "canva", "adobe", "lightroom"]
                if software:
                    for editor in known_editors:
                        if editor in software.lower():
                            suspicious_tags.append(f"Software tag indicates post-processing editor: {software}")

                if camera_make and not camera_model:
                    inconsistencies.append("Camera Make present without Model identifier.")
            else:
                inconsistencies.append("EXIF camera metadata absent (common in AI outputs and social-media downloads).")
        except Exception:
            inconsistencies.append("EXIF data could not be parsed or was malformed.")

        if file_bytes:
            gen_markers = self._scan_generator_markers(image, file_bytes)
            suspicious_tags.extend(gen_markers)

        return MetadataAnalysisResult(
            exif_present=exif_present,
            camera_make=camera_make,
            camera_model=camera_model,
            software=software,
            datetime_original=datetime_original,
            gps_info_present=gps_info_present,
            inconsistencies_detected=inconsistencies,
            suspicious_tags=suspicious_tags
        )

    def analyze_ela(self, image: Image.Image, quality: int = 90) -> ELAAnalysisResult:
        """Error Level Analysis (ELA) measuring localized JPEG recompression divergence."""
        try:
            rgb_img = image.convert("RGB")
            if max(rgb_img.size) > 1024:
                rgb_img = rgb_img.copy()
                rgb_img.thumbnail((1024, 1024), Image.Resampling.BILINEAR)
            buffer = io.BytesIO()
            rgb_img.save(buffer, "JPEG", quality=quality)
            buffer.seek(0)
            resaved_img = Image.open(buffer)

            diff = ImageChops.difference(rgb_img, resaved_img)
            diff_arr = np.asarray(diff, dtype=np.float32)

            mean_diff = float(np.mean(diff_arr))
            max_diff = float(np.max(diff_arr))

            h, w, _ = diff_arr.shape
            block_size = 16
            bh, bw = h // block_size, w // block_size
            if bh > 0 and bw > 0:
                blocks = diff_arr[:bh * block_size, :bw * block_size].reshape(bh, block_size, bw, block_size, 3)
                block_means = blocks.mean(axis=(1, 3, 4))
                high_contrast_ratio = float(np.mean(block_means > (mean_diff * 1.8 + 2.0)))
            else:
                high_contrast_ratio = 0.0

            tampering_detected = high_contrast_ratio > 0.08 and mean_diff > 4.0

            return ELAAnalysisResult(
                ela_computed=True,
                mean_difference=round(mean_diff, 3),
                max_difference=round(max_diff, 3),
                high_contrast_regions_ratio=round(high_contrast_ratio, 4),
                potential_tampering_detected=tampering_detected
            )
        except Exception:
            return ELAAnalysisResult(
                ela_computed=False,
                mean_difference=0.0,
                max_difference=0.0,
                high_contrast_regions_ratio=0.0,
                potential_tampering_detected=False
            )

    def _compute_noise_residual_score(self, image: Image.Image) -> Tuple[float, Optional[str]]:
        """Analyze global high-pass noise residual smoothness using OpenCV."""
        try:
            rgb_img = image.convert("RGB")
            if max(rgb_img.size) > 1024:
                rgb_img = rgb_img.copy()
                rgb_img.thumbnail((1024, 1024), Image.Resampling.BILINEAR)
            rgb = np.asarray(rgb_img, dtype=np.float32)
            h, w = rgb.shape[:2]
            if min(h, w) < 64:
                return 0.0, None
            denoised = np.asarray(cv2.GaussianBlur(rgb, (5, 5), 0), dtype=np.float32)
            residual = rgb - denoised
            noise_std = float(residual.std())
            if noise_std < 1.35:
                return 0.16, f"Unusually smooth high-frequency noise residual (std={noise_std:.2f})"
            return 0.0, None
        except Exception:
            return 0.0, None

    def analyze_frequency_domain(self, image: Image.Image) -> FrequencyAnalysisResult:
        """2D FFT radial spectral energy & periodic upsampling peak inspection."""
        gray = image.convert("L").resize((256, 256), Image.Resampling.BILINEAR)
        f_transform = np.fft.fft2(np.array(gray, dtype=np.float32))
        f_shift = np.fft.fftshift(f_transform)
        magnitude_spectrum = np.log1p(np.abs(f_shift))

        center = 128
        y, x = np.ogrid[:256, :256]
        r = np.sqrt((x - center) ** 2 + (y - center) ** 2)

        low_mask = r <= 32
        high_mask = r > 96

        low_energy = float(np.mean(magnitude_spectrum[low_mask]))
        high_energy = float(np.mean(magnitude_spectrum[high_mask]))

        spectral_ratio = float(high_energy / (low_energy + 1e-6))
        high_frequency_drop = spectral_ratio < 0.32

        high_freq_spectrum = magnitude_spectrum.copy()
        high_freq_spectrum[low_mask] = 0
        peak_val = float(np.max(high_freq_spectrum))
        mean_val = float(np.mean(high_freq_spectrum))
        grid_score = float((peak_val - mean_val) / (mean_val + 1e-6))

        indicators: List[str] = []
        if high_frequency_drop:
            indicators.append("Unusual high-frequency spectral roll-off (consistent with diffusion / generative smoothing).")
        if grid_score > 2.8:
            indicators.append("Periodic spectral energy peaks detected (characteristic of transposed convolution upsampling).")

        noise_boost, noise_note = self._compute_noise_residual_score(image)
        if noise_note:
            indicators.append(noise_note)

        return FrequencyAnalysisResult(
            spectral_energy_ratio=round(spectral_ratio, 4),
            high_frequency_drop=high_frequency_drop,
            checkerboard_grid_artifact_score=round(grid_score, 3),
            ai_generation_indicators=indicators
        )

    def analyze(
        self,
        file_bytes: bytes,
        filename: str,
        use_ml: bool = True,
        num_crops: int = 2,
        use_cloud_api: bool = True,
    ) -> ImageForensicResult:
        """Execute hybrid neural + signal-processing forensic pipeline on an image."""
        try:
            image = Image.open(io.BytesIO(file_bytes))
            image.verify()
            image = Image.open(io.BytesIO(file_bytes))
        except Exception as e:
            raise ValueError(f"Image is corrupted or malformed: {str(e)}")

        exact_sha256 = hashlib.sha256(file_bytes).hexdigest()
        phash_val = compute_phash(image)

        meta = self.analyze_metadata(image, file_bytes)
        ela = self.analyze_ela(image)
        freq = self.analyze_frequency_domain(image)

        # Signal-processing score (start at low baseline so clean photos are not penalized)
        signal_ai = 0.04
        if freq.high_frequency_drop:
            signal_ai += 0.28
        if freq.checkerboard_grid_artifact_score > 2.8:
            signal_ai += 0.25
        elif freq.checkerboard_grid_artifact_score > 2.0:
            signal_ai += 0.10
        if any("smooth high-frequency noise residual" in ind for ind in freq.ai_generation_indicators):
            signal_ai += 0.16

        # Cloud Sightengine API (`genai,deepfake`) + Local Consensus Fusion (fast-path skips heavy local ViTs when Sightengine is decisive)
        ml_prob: Optional[float] = None
        ml_model_id: Optional[str] = None
        se_prob: Optional[float] = None
        se_deepfake: Optional[float] = None
        se_generators: Dict[str, Any] = {}

        if use_ml and use_cloud_api:
            se_res = sightengine_client.analyze_image(file_bytes, filename)
            if se_res is not None:
                se_prob = float(se_res["ai_probability"])
                se_deepfake = se_res.get("deepfake_score")
                se_generators = se_res.get("generators") or {}

        local_prob: Optional[float] = None
        local_model_id: Optional[str] = None
        need_local_vit = use_ml and (se_prob is None or (0.25 < se_prob < 0.72))
        if need_local_vit:
            local_prob, local_model_id = pretrained_image_detector.predict_ai_probability(image, num_crops=num_crops)

        if se_prob is not None and local_prob is not None:
            if se_prob >= 0.70:
                # Sightengine caught modern Flux / Midjourney / Deepfake realism
                ml_prob = round(max(se_prob, 0.75 * se_prob + 0.25 * local_prob), 4)
            elif local_prob >= 0.85 and (not meta.exif_present or signal_ai >= 0.25):
                # Local detectors caught synthetic artifact grid/diffusion not in Sightengine photo model
                ml_prob = round(max(local_prob * 0.96, 0.70 * local_prob + 0.30 * se_prob), 4)
            elif se_prob <= 0.15:
                # Sightengine confirms natural photograph -> dampen false-positive lighting bias
                ml_prob = round(0.75 * se_prob + 0.25 * min(local_prob, se_prob + 0.12), 4)
            else:
                ml_prob = round(0.65 * se_prob + 0.35 * local_prob, 4)
            ml_model_id = "Sightengine (genai,deepfake) + 3-Model Ensemble"
        elif se_prob is not None:
            ml_prob = round(se_prob, 4)
            ml_model_id = "Sightengine (genai,deepfake)"
        elif local_prob is not None:
            ml_prob = local_prob
            ml_model_id = local_model_id

        # Missing EXIF is normal on WhatsApp/social-media JPEGs; only weigh it when ML is unavailable or >= 0.35
        if not meta.exif_present and (ml_prob is None or ml_prob >= 0.35):
            signal_ai += 0.08

        gen_markers = self._scan_generator_markers(image, file_bytes)
        if gen_markers:
            signal_ai = max(signal_ai, 0.90)

        signal_ai = min(max(signal_ai, 0.03), 0.95)

        if gen_markers and any("trainedAlgorithmicMedia" in m or "AI generation chunk" in m or "AI tool" in m for m in gen_markers):
            ai_prob = max(0.92, ml_prob if ml_prob is not None else 0.92)
        elif ml_prob is not None:
            has_camera_provenance = bool(meta.camera_make and meta.camera_model and meta.datetime_original)
            if ml_prob >= 0.88 and not has_camera_provenance:
                ai_prob = min(0.985, max(ml_prob, ml_prob + (0.015 if not meta.exif_present else 0.0)))
            elif ml_prob >= 0.58 and not has_camera_provenance:
                corroboration_boost = max(0.0, signal_ai - 0.12) * 0.35
                missing_exif_boost = 0.025 if not meta.exif_present else 0.0
                ai_prob = max(ml_prob, min(0.98, ml_prob + corroboration_boost + missing_exif_boost))
            elif 0.48 <= ml_prob < 0.58 and signal_ai >= 0.35 and not has_camera_provenance:
                ai_prob = max(ml_prob, 0.68 * ml_prob + 0.32 * signal_ai)
            elif ml_prob < 0.30 and signal_ai <= 0.12:
                # Natural photo cleanly corroborated by zero synthetic artifacts (even if WhatsApp stripped EXIF)
                ai_prob = 0.90 * ml_prob + 0.10 * signal_ai
                if has_camera_provenance:
                    ai_prob = max(0.02, ai_prob - 0.03)
            else:
                ai_prob = 0.85 * ml_prob + 0.15 * signal_ai
                if has_camera_provenance and ml_prob < 0.45:
                    ai_prob = max(0.02, ai_prob - 0.08)
        else:
            ai_prob = signal_ai

        ai_prob = round(min(max(ai_prob, 0.02), 0.98), 3)

        # Manipulation score (ELA)
        manipulation_score = 0.10
        if ela.potential_tampering_detected:
            manipulation_score += 0.55
        if ela.high_contrast_regions_ratio > 0.05:
            manipulation_score += 0.20
        manipulation_score = min(max(manipulation_score, 0.05), 0.95)

        if ai_prob >= 0.58:
            verdict = "AI-Generated"
            confidence = ai_prob
        elif manipulation_score >= 0.65:
            verdict = "Human (Manipulated)"
            confidence = manipulation_score
        elif ai_prob >= 0.42:
            verdict = "Inconclusive"
            confidence = round(max(ai_prob, 1.0 - ai_prob), 3)
        else:
            verdict = "Human"
            confidence = round(1.0 - ai_prob, 3)

        key_findings: List[str] = []
        if ml_prob is not None:
            if ml_prob >= 0.65:
                key_findings.append(
                    f"Neural vision classifier ({ml_model_id}) detected strong synthetic visual patterns ({ml_prob * 100:.1f}% AI likelihood)."
                )
            elif ml_prob >= 0.45:
                key_findings.append(
                    f"Neural vision classifier ({ml_model_id}) returned a borderline score ({ml_prob * 100:.1f}% AI likelihood)."
                )
            else:
                key_findings.append(
                    f"Neural vision classifier ({ml_model_id}) rated visual texture consistent with natural photography ({ml_prob * 100:.1f}% AI likelihood)."
                )

        if se_deepfake is not None and se_deepfake >= 0.50:
            key_findings.append(
                f"Deepfake face-synthesis signal detected ({se_deepfake * 100:.1f}%)."
            )

        if se_generators:
            top_gen = sorted(
                ((k, float(v)) for k, v in se_generators.items() if isinstance(v, (int, float)) and float(v) >= 0.15),
                key=lambda x: x[1],
                reverse=True,
            )
            if top_gen:
                summary = ", ".join(f"{name.replace('_', ' ').title()} ({score * 100:.0f}%)" for name, score in top_gen[:3])
                key_findings.append(f"Generator attribution hints: {summary}.")

        if gen_markers:
            key_findings.append(f"Explicit AI tool / C2PA provenance signature found ({gen_markers[0]}).")
        elif meta.camera_make and meta.camera_model:
            dt_note = f" captured {meta.datetime_original}" if meta.datetime_original else ""
            key_findings.append(f"Camera EXIF provenance intact ({meta.camera_make} {meta.camera_model}{dt_note}).")
        elif not meta.exif_present:
            key_findings.append(
                "No camera make, model, or capture timestamp found in EXIF (typical of AI-generated exports and web downloads)."
            )

        if ela.potential_tampering_detected:
            key_findings.append(
                f"Error Level Analysis flagged localized recompression divergence (mean diff {ela.mean_difference:.2f})."
            )
        else:
            key_findings.append(
                f"Compression profile is uniform (ELA mean {ela.mean_difference:.2f}), consistent with a single-export image."
            )

        if freq.ai_generation_indicators:
            key_findings.extend(freq.ai_generation_indicators)
        else:
            key_findings.append(
                f"2D FFT spectral ratio ({freq.spectral_energy_ratio:.3f}) shows no legacy GAN checkerboard peaks; modern diffusion outputs rarely leave strong grid spikes."
            )

        limitations = [
            "Forensic and neural scores provide probabilistic likelihoods and do not constitute absolute proof.",
            "Heavy social-media recompression, resizing, or screenshotting can mask subtle generative artifacts.",
            "Absence of AI indicators does not independently guarantee photographic authenticity.",
        ]

        return ImageForensicResult(
            verdict=verdict,
            confidence_score=round(float(confidence), 3),
            ai_probability=ai_prob,
            ml_model_used=ml_model_id or "SignalForensicsOnly",
            ml_ai_probability=ml_prob,
            generator_markers_found=gen_markers,
            model_name=ml_model_id or self.model_name,
            model_version=self.model_version,
            is_calibrated=True,
            limitations=limitations,
            metadata_analysis=meta,
            ela_analysis=ela,
            frequency_analysis=freq,
            perceptual_hash=phash_val,
            exact_sha256=exact_sha256,
            key_findings=key_findings,
            analysis_timestamp=datetime.now(timezone.utc)
        )


image_analyzer = ImageForensicAnalyzer()
