"""
3-Model Neural Consensus AI-Image Detector Adapter.
Combines:
1. Smogy/SMOGY-Ai-images-detector (modern Flux/DALL-E/SDXL vs casual real photography)
2. Organika/sdxl-detector (diffusion / SDXL specialist)
3. umm-maybe/AI-image-detector (legacy ViT general baseline)
with Multi-Crop + Face-ROI Test-Time Augmentation (TTA) and 2-of-3 outlier-resistant consensus.
"""
import threading
from typing import List, Optional, Tuple
from PIL import Image
from app.core.config import settings

_AI_LABEL_TOKENS = ("artificial", "ai", "fake", "generated", "synthetic", "diffusion", "gan")
_HUMAN_LABEL_TOKENS = ("human", "real", "natural", "authentic", "camera", "hum")


class PretrainedImageAIDetector:
    def __init__(self):
        self._lock = threading.Lock()
        self._pipelines: List[Tuple[str, float, object]] = []
        self._load_attempted = False
        self._model_id: Optional[str] = None

    def _ensure_loaded(self) -> bool:
        if not settings.ENABLE_ML_MODELS:
            return False
        if self._pipelines:
            return True
        if self._load_attempted:
            return False

        with self._lock:
            if self._pipelines:
                return True
            if self._load_attempted:
                return False
            self._load_attempted = True
            loaded: List[Tuple[str, float, object]] = []
            try:
                from transformers import pipeline
                candidates = [
                    (settings.AI_IMAGE_MODEL_ID, 0.46),
                    (settings.AI_IMAGE_SECONDARY_MODEL_ID, 0.29),
                    (settings.AI_IMAGE_TERTIARY_MODEL_ID, 0.25),
                ]
                seen_ids = set()
                for model_id, base_weight in candidates:
                    if not model_id or model_id in seen_ids:
                        continue
                    seen_ids.add(model_id)
                    try:
                        pipe = pipeline("image-classification", model=model_id, device=-1)
                        loaded.append((model_id, base_weight, pipe))
                    except Exception:
                        continue
            except Exception:
                loaded = []

            self._pipelines = loaded
            if loaded:
                self._model_id = " + ".join(m for m, _, _ in loaded)
                return True
            self._model_id = None
            return False

    def _score_outputs(self, outputs) -> float:
        ai_prob = 0.0
        human_prob = 0.0
        for item in outputs:
            label = str(item.get("label", "")).lower()
            score = float(item.get("score", 0.0))
            if any(tok in label for tok in _AI_LABEL_TOKENS):
                ai_prob = max(ai_prob, score)
            elif any(tok in label for tok in _HUMAN_LABEL_TOKENS):
                human_prob = max(human_prob, score)

        if ai_prob == 0.0 and human_prob > 0.0:
            ai_prob = max(0.0, min(1.0, 1.0 - human_prob))
        elif ai_prob + human_prob > 0.0:
            ai_prob = ai_prob / (ai_prob + human_prob)
        return float(ai_prob)

    def _detect_face_crop(self, rgb: Image.Image) -> Optional[Image.Image]:
        """Locate the largest human/generated face and return a padded square ROI crop."""
        try:
            import cv2
            import numpy as np

            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            detector = cv2.CascadeClassifier(cascade_path)
            if detector.empty():
                return None

            gray = cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2GRAY)
            # Downscale oversized images before Haar detection for speed
            scale = 1.0
            h, w = gray.shape[:2]
            if max(h, w) > 800:
                scale = 800.0 / float(max(h, w))
                gray_small = cv2.resize(gray, (int(w * scale), int(h * scale)))
            else:
                gray_small = gray

            faces = detector.detectMultiScale(gray_small, scaleFactor=1.1, minNeighbors=4, minSize=(36, 36))
            if len(faces) == 0:
                return None

            fx, fy, fw, fh = max(faces, key=lambda b: int(b[2]) * int(b[3]))
            fx, fy, fw, fh = int(fx / scale), int(fy / scale), int(fw / scale), int(fh / scale)
            pad = int(max(fw, fh) * 0.35)
            cx, cy = fx + fw // 2, fy + fh // 2
            half = max(fw, fh) // 2 + pad
            x1, y1 = max(0, cx - half), max(0, cy - half)
            x2, y2 = min(w, cx + half), min(h, cy + half)
            if x2 - x1 < 48 or y2 - y1 < 48:
                return None
            return rgb.crop((x1, y1, x2, y2))
        except Exception:
            return None

    def _build_tta_views(self, rgb: Image.Image, num_crops: int = 4):
        """
        Build aspect-preserving multi-crop + Face-ROI Test-Time Augmentation (TTA) views so
        portrait/landscape images are not squished into 224x224 and local facial/skin
        details are inspected at native resolution.
        """
        from PIL import ImageOps

        w, h = rgb.size
        views = [(0.38, rgb)]
        if num_crops <= 1 or min(w, h) < 96:
            return [(1.0, rgb)], False

        side = min(w, h)
        cx, cy = (w - side) // 2, (h - side) // 2
        center_crop = rgb.crop((cx, cy, cx + side, cy + side))
        views.append((0.28, center_crop))

        if num_crops >= 3:
            if h > w * 1.15:
                upper_crop = rgb.crop((0, 0, w, w))
                views.append((0.17, upper_crop))
            elif w > h * 1.15:
                zoom_side = max(64, int(side * 0.78))
                zx, zy = (w - zoom_side) // 2, (h - zoom_side) // 2
                views.append((0.17, rgb.crop((zx, zy, zx + zoom_side, zy + zoom_side))))
            else:
                zoom_side = max(64, int(side * 0.75))
                zx, zy = (w - zoom_side) // 2, (h - zoom_side) // 2
                views.append((0.17, rgb.crop((zx, zy, zx + zoom_side, zy + zoom_side))))

        has_face_roi = False
        if num_crops >= 4:
            face_crop = self._detect_face_crop(rgb)
            if face_crop is not None:
                views.append((0.17, face_crop))
                has_face_roi = True
            else:
                views.append((0.17, ImageOps.mirror(center_crop)))

        total_w = sum(weight for weight, _ in views)
        return [(weight / total_w, img) for weight, img in views], has_face_roi

    def predict_ai_probability(
        self,
        image: Image.Image,
        num_crops: int = 2,
    ) -> Tuple[Optional[float], Optional[str]]:
        """
        Return (ai_probability in [0, 1], model_id) using Dual-Model Ensemble + Multi-Crop TTA,
        or (None, None) if ML models are unavailable.
        """
        if not self._ensure_loaded() or not self._pipelines:
            return None, None

        try:
            rgb = image.convert("RGB")
            views, _ = self._build_tta_views(rgb, num_crops=num_crops)
            batch_imgs = [img for _, img in views]

            model_scores: List[Tuple[float, float]] = []
            for _, base_weight, pipe in self._pipelines:
                batch_outputs = pipe(batch_imgs, batch_size=len(batch_imgs), top_k=5)
                if len(views) == 1 and isinstance(batch_outputs, list) and batch_outputs and isinstance(batch_outputs[0], dict):
                    batch_outputs = [batch_outputs]

                view_probs = [self._score_outputs(outputs) for outputs in batch_outputs]
                tta_prob = sum(view_weight * vp for (view_weight, _), vp in zip(views, view_probs))
                model_scores.append((base_weight, float(tta_prob)))

            total_w = sum(w for w, _ in model_scores) or 1.0
            avg_prob = sum((w / total_w) * p for w, p in model_scores)

            if len(model_scores) >= 3:
                sorted_p = sorted(p for _, p in model_scores)
                low_p, mid_p, high_p = sorted_p[0], sorted_p[1], sorted_p[2]
                if low_p >= 0.60:
                    # Unanimous AI across all 3 architectures
                    ensemble_prob = 0.50 * high_p + 0.50 * avg_prob
                elif high_p <= 0.40:
                    # Unanimous Human across all 3 architectures
                    ensemble_prob = 0.50 * low_p + 0.50 * avg_prob
                elif mid_p <= 0.42 and low_p <= 0.25:
                    # Strong 2-of-3 Human majority overrides single-model false positive (e.g. dark flash/lighting)
                    human_pair = 0.60 * low_p + 0.40 * mid_p
                    ensemble_prob = 0.85 * human_pair + 0.15 * high_p
                elif mid_p >= 0.65 and high_p >= 0.85:
                    # Strong 2-of-3 AI majority catches modern Flux/Midjourney even if older model misses
                    ai_pair = 0.60 * high_p + 0.40 * mid_p
                    ensemble_prob = 0.85 * ai_pair + 0.15 * low_p
                else:
                    ensemble_prob = avg_prob
            elif len(model_scores) == 2:
                probs = [p for _, p in model_scores]
                max_p, min_p = max(probs), min(probs)
                if max_p >= 0.90 and min_p >= 0.65:
                    ensemble_prob = 0.55 * max_p + 0.45 * avg_prob
                elif max_p <= 0.45 and min_p <= 0.12:
                    ensemble_prob = 0.75 * min_p + 0.25 * avg_prob
                else:
                    ensemble_prob = avg_prob
            else:
                ensemble_prob = avg_prob

            return round(float(ensemble_prob), 4), self._model_id
        except Exception:
            return None, None

    def predict_batch_fast(self, images: List[Image.Image]) -> Tuple[List[Optional[float]], Optional[str]]:
        """Score a batch of images (e.g. video keyframes) in one batched pass per primary/secondary model."""
        if not images or not self._ensure_loaded() or not self._pipelines:
            return [None] * len(images), None
        try:
            rgb_list = [img.convert("RGB") for img in images]
            active_pipes = self._pipelines[:2]  # primary + secondary for fast multi-frame consensus
            per_image_scores: List[List[Tuple[float, float]]] = [[] for _ in rgb_list]
            for _, base_weight, pipe in active_pipes:
                outputs_list = pipe(rgb_list, batch_size=len(rgb_list), top_k=5)
                if len(rgb_list) == 1 and isinstance(outputs_list, list) and outputs_list and isinstance(outputs_list[0], dict):
                    outputs_list = [outputs_list]
                for i, out in enumerate(outputs_list):
                    per_image_scores[i].append((base_weight, self._score_outputs(out)))

            results: List[Optional[float]] = []
            for pairs in per_image_scores:
                if not pairs:
                    results.append(None)
                else:
                    tw = sum(w for w, _ in pairs) or 1.0
                    results.append(round(sum((w / tw) * p for w, p in pairs), 4))
            used_id = " + ".join(m for m, _, _ in active_pipes)
            return results, used_id
        except Exception:
            return [None] * len(images), None


pretrained_image_detector = PretrainedImageAIDetector()
