import hashlib
import io
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
import cv2
import numpy as np
import imageio_ffmpeg
from PIL import Image
from app.schemas.forensics import VideoForensicResult, VideoFrameAnalysis
from app.forensics.image_analyzer import image_analyzer
from app.fingerprinting.engine import hamming_distance
from app.ml.image_detector import pretrained_image_detector
from app.services.sightengine_client import sightengine_client


_AI_VIDEO_GENERATOR_TOKENS = (
    "sora",
    "runway",
    "gen-2",
    "gen-3",
    "kling",
    "pika",
    "luma",
    "dream machine",
    "veo",
    "hailuo",
    "minimax",
    "haiper",
    "heygen",
    "d-id",
    "synthesia",
    "comfyui",
    "animatediff",
    "stable video",
    "cogvideo",
    "wan2",
)

_CAMERA_VIDEO_TOKENS = (
    "apple",
    "quicktime",
    "iphone",
    "ipad",
    "samsung",
    "android",
    "gopro",
    "dji",
    "canon",
    "sony",
    "nikon",
    "pixel",
)


class VideoForensicAnalyzer:
    def __init__(self):
        self.ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    def get_video_metadata(self, video_path: str) -> Dict[str, Any]:
        """Extract duration, resolution, audio presence, and container/generator metadata via ffmpeg."""
        cmd = [self.ffmpeg_exe, "-i", video_path]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stderr = proc.stderr
        stderr_l = stderr.lower()

        duration_sec = 0.0
        width = 1920
        height = 1080

        dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", stderr)
        if dur_match:
            hours, mins, secs = dur_match.groups()
            duration_sec = int(hours) * 3600 + int(mins) * 60 + float(secs)

        res_match = re.search(r",\s*(\d{3,4})x(\d{3,4})", stderr)
        if res_match:
            width = int(res_match.group(1))
            height = int(res_match.group(2))

        ai_tags = [tok for tok in _AI_VIDEO_GENERATOR_TOKENS if re.search(rf"\b{re.escape(tok)}\b", stderr_l)]
        cam_tags = [tok for tok in _CAMERA_VIDEO_TOKENS if re.search(rf"\b{re.escape(tok)}\b", stderr_l)]

        return {
            "duration_seconds": max(duration_sec, 1.0),
            "resolution": f"{width}x{height}",
            "width": width,
            "height": height,
            "has_audio": "audio:" in stderr_l,
            "ai_generator_tags": ai_tags,
            "camera_hardware_tags": cam_tags,
        }

    def _analyze_audio_track(self, video_path: str) -> Tuple[float, Optional[str]]:
        """Inspect decoded audio PCM stream for ultra-clean synthetic TTS noise floors."""
        try:
            cmd = [
                self.ffmpeg_exe, "-y", "-i", video_path,
                "-vn", "-t", "12", "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1",
            ]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if len(proc.stdout) < 16000 * 2:  # < 1 second
                return 0.0, None
            pcm = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
            abs_pcm = np.abs(pcm)
            rms = float(np.sqrt(np.mean(pcm ** 2)))
            if rms < 0.003:
                return 0.0, None
            dead_silence_ratio = float(np.mean(abs_pcm < 2e-4))
            # Studio AI TTS tracks often drop cleanly to near-exact zero between spoken phrases (> 30% dead floor)
            if dead_silence_ratio > 0.32 and rms > 0.02:
                return 0.08, f"Audio stream shows zero-floor digital silence gaps ({dead_silence_ratio * 100:.0f}%), common in synthetic TTS voiceovers."
            return 0.0, None
        except Exception:
            return 0.0, None

    def sample_frames(
        self,
        video_path: str,
        duration_seconds: float,
        max_frames: int = 12
    ) -> Tuple[List[Tuple[float, str]], float]:
        """
        Extract evenly spaced lossless PNG frames across the full video duration.
        Returns (list of (timestamp_seconds, png_path), sampling_interval_seconds).
        """
        temp_dir = tempfile.mkdtemp(prefix="verity_video_")
        output_pattern = os.path.join(temp_dir, "frame_%04d.png")

        interval = max(0.5, duration_seconds / float(max_frames))
        fps_expr = f"1/{interval:.3f}"

        cmd = [
            self.ffmpeg_exe,
            "-y",
            "-i", video_path,
            "-vf", f"fps={fps_expr}",
            "-vframes", str(max_frames),
            output_pattern
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        sampled_files = sorted(f for f in os.listdir(temp_dir) if f.endswith(".png"))
        results = []
        for i, fname in enumerate(sampled_files):
            t = round(i * interval, 2)
            results.append((t, os.path.join(temp_dir, fname)))

        return results, round(interval, 2)

    def analyze(self, video_bytes: bytes, filename: str, max_frames: int = 8) -> VideoForensicResult:
        """
        Execute multi-frame neural + temporal shimmer video authenticity pipeline:
        1. Probe duration and resolution.
        2. Sample evenly spaced lossless PNG frames across the entire video.
        3. Query Sightengine keyframes in parallel (fast path) and/or batch local ViT inference.
        4. Combine mean + top-K frame scores with inter-frame temporal stability, optical flow & shimmer.
        """
        video_sha256 = hashlib.sha256(video_bytes).hexdigest()
        with tempfile.NamedTemporaryFile(suffix=os.path.splitext(filename)[1] or ".mp4", delete=False) as tmp:
            tmp.write(video_bytes)
            tmp_video_path = tmp.name

        try:
            meta = self.get_video_metadata(tmp_video_path)
            duration = meta["duration_seconds"]

            # Cloud Sightengine Video (`genai`) check first when API keys are set
            se_video = sightengine_client.analyze_video(video_bytes, filename)
            if se_video is not None:
                se_ai = min(0.985, max(0.02, float(se_video["ai_probability"])))
                se_frames = se_video.get("frames") or []
                se_gens = se_video.get("generators") or {}

                frame_analyses: List[VideoFrameAnalysis] = []
                suspicious_times: List[float] = []
                for idx, frm in enumerate(se_frames):
                    info = frm.get("info") or {}
                    ts = round(float(info.get("timestamp", info.get("position", idx * 1.0))), 2)
                    t_obj = frm.get("type") or {}
                    f_ai = float(max(t_obj.get("ai_generated", frm.get("ai_generated", se_ai)), t_obj.get("deepfake", frm.get("deepfake", 0.0))))
                    is_susp = f_ai >= 0.55
                    if is_susp:
                        suspicious_times.append(ts)
                    frame_analyses.append(
                        VideoFrameAnalysis(
                            frame_number=idx + 1,
                            timestamp_seconds=ts,
                            frame_hash="sightengine",
                            is_suspicious=is_susp,
                            ai_score=round(f_ai, 3),
                            ml_ai_probability=round(f_ai, 4),
                            artifacts=[],
                        )
                    )

                overall_verdict = "AI-Generated" if se_ai >= 0.52 else "Human"
                conf = round(se_ai if overall_verdict == "AI-Generated" else 1.0 - se_ai, 3)
                key_findings = [
                    f"Sightengine Video (`genai`) analyzed {max(1, len(frame_analyses))} frame sample(s) across {round(duration, 2)}s ({meta['resolution']}): {se_ai * 100:.1f}% AI likelihood.",
                ]
                top_gens = sorted(
                    ((k, float(v)) for k, v in se_gens.items() if isinstance(v, (int, float)) and float(v) >= 0.15),
                    key=lambda x: x[1],
                    reverse=True,
                )
                if top_gens:
                    key_findings.append(
                        "Video generator attribution: "
                        + ", ".join(f"{name.replace('_', ' ').title()} ({score * 100:.0f}%)" for name, score in top_gens[:3])
                    )
                if suspicious_times:
                    key_findings.append(
                        f"Flagged {len(suspicious_times)} timestamp(s): {', '.join(f'{t}s' for t in suspicious_times[:6])}."
                    )

                return VideoForensicResult(
                    duration_seconds=round(duration, 2),
                    resolution=meta["resolution"],
                    total_frames_estimated=int(duration * 30),
                    frames_sampled_count=len(frame_analyses),
                    sampling_interval_seconds=round(duration / max(1, len(frame_analyses)), 2),
                    overall_verdict=overall_verdict,
                    average_ai_confidence=round(se_ai, 3),
                    ai_probability=round(se_ai, 3),
                    confidence_score=conf,
                    ml_model_used="Sightengine Video (genai)",
                    suspicious_timestamps=suspicious_times,
                    sampled_frames_analysis=frame_analyses,
                    temporal_consistency_score=1.0,
                    exact_sha256=video_sha256,
                    key_findings=key_findings,
                    limitations=[
                        "Cloud API frame sampling evaluates key intervals across the uploaded video.",
                        "Heavy social-media recompression can reduce subtle generative textures.",
                    ],
                    analysis_timestamp=datetime.now(timezone.utc),
                )

            sampled_frames, interval_seconds = self.sample_frames(
                tmp_video_path, duration_seconds=duration, max_frames=max_frames
            )

            # Load sampled frame bytes & run fast signal forensics + optical flow
            loaded_frames: List[Tuple[int, float, bytes, Any, Optional[np.ndarray]]] = []
            for idx, (t, fpath) in enumerate(sampled_frames):
                try:
                    with open(fpath, "rb") as f:
                        f_bytes = f.read()
                    sig_res = image_analyzer.analyze(
                        f_bytes, f"frame_{idx}.png", use_ml=False, use_cloud_api=False
                    )
                    img_cv = cv2.imread(fpath, cv2.IMREAD_GRAYSCALE)
                    loaded_frames.append((idx, t, f_bytes, sig_res, img_cv))
                except Exception:
                    pass
                finally:
                    if os.path.exists(fpath):
                        try:
                            os.remove(fpath)
                        except Exception:
                            pass

            # Query up to 4 evenly spaced keyframes against Sightengine in parallel
            cloud_frame_indices: List[int] = []
            if sightengine_client.is_configured() and loaded_frames:
                n_s = len(loaded_frames)
                raw_indices = sorted({0, n_s // 3, (2 * n_s) // 3, n_s - 1})
                cloud_frame_indices = [i for i in raw_indices if 0 <= i < n_s]

            se_scores: Dict[int, float] = {}
            se_used_on_frames = False
            if cloud_frame_indices:
                with ThreadPoolExecutor(max_workers=min(4, len(cloud_frame_indices))) as pool:
                    futures = {
                        i: pool.submit(sightengine_client.analyze_image, loaded_frames[i][2], f"frame_{i}.png")
                        for i in cloud_frame_indices
                    }
                    for i, fut in futures.items():
                        try:
                            se_res = fut.result()
                            if se_res is not None:
                                se_used_on_frames = True
                                se_scores[i] = float(se_res["ai_probability"])
                        except Exception:
                            pass

            # Decide whether Sightengine is already decisive or if batched local ViT is needed
            se_vals = list(se_scores.values())
            se_mean = float(np.mean(se_vals)) if se_vals else None
            need_local_batch = (se_mean is None) or (0.22 < se_mean < 0.72)

            local_batch_probs: List[Optional[float]] = [None] * len(loaded_frames)
            ml_model_used: Optional[str] = None
            if need_local_batch and loaded_frames:
                pil_frames = []
                for _, _, f_bytes, _, _ in loaded_frames:
                    with Image.open(io.BytesIO(f_bytes)) as im:
                        pil_frames.append(im.convert("RGB"))
                local_batch_probs, ml_model_used = pretrained_image_detector.predict_batch_fast(pil_frames)

            frame_analyses: List[VideoFrameAnalysis] = []
            ai_probs: List[float] = []
            frame_hashes: List[str] = []
            suspicious_times: List[float] = []
            prev_gray: Optional[np.ndarray] = None
            prev_hp: Optional[np.ndarray] = None
            shimmer_diffs: List[float] = []
            hp_flicker: List[float] = []
            flow_spike_ratios: List[float] = []

            for pos, (idx, t, _, res, img_cv) in enumerate(loaded_frames):
                local_p = local_batch_probs[pos] if pos < len(local_batch_probs) else None
                se_p = se_scores.get(pos)
                if se_p is not None and local_p is not None:
                    if se_p >= 0.65:
                        frame_ai = max(local_p, se_p)
                    elif se_p <= 0.15 and local_p < 0.60:
                        frame_ai = 0.70 * se_p + 0.30 * local_p
                    else:
                        frame_ai = 0.65 * se_p + 0.35 * local_p
                elif se_p is not None:
                    frame_ai = se_p
                elif local_p is not None:
                    frame_ai = local_p
                elif se_mean is not None:
                    frame_ai = se_mean
                else:
                    frame_ai = float(res.ai_probability)

                is_susp = frame_ai >= 0.55 or res.verdict == "AI-Generated"
                if is_susp:
                    suspicious_times.append(t)

                frame_hashes.append(res.perceptual_hash)
                ai_probs.append(float(frame_ai))

                if img_cv is not None:
                    small_u8 = cv2.resize(img_cv, (128, 128))
                    small = small_u8.astype(np.float32)
                    hp = small - cv2.GaussianBlur(small, (5, 5), 0)
                    if prev_gray is not None and prev_hp is not None:
                        diff = float(np.mean(np.abs(prev_gray - small))) / 255.0
                        hp_diff = float(np.mean(np.abs(prev_hp - hp))) / 255.0
                        shimmer_diffs.append(diff)
                        hp_flicker.append(hp_diff)
                        try:
                            flow_buf = np.zeros((small_u8.shape[0], small_u8.shape[1], 2), dtype=np.float32)
                            flow = cv2.calcOpticalFlowFarneback(
                                prev_gray.astype(np.uint8), small_u8,
                                flow_buf, 0.5, 2, 11, 2, 5, 1.1, 0,
                            )
                            mag = np.sqrt(flow[:, :, 0] ** 2 + flow[:, :, 1] ** 2)
                            p50 = float(np.median(mag))
                            p95 = float(np.percentile(mag, 95))
                            if p95 > 0.6:
                                flow_spike_ratios.append(p95 / (p50 + 0.15))
                        except Exception:
                            pass
                    prev_gray = small
                    prev_hp = hp

                artifacts = list(res.frequency_analysis.ai_generation_indicators)
                if res.ela_analysis.potential_tampering_detected:
                    artifacts.append("Compression divergence")

                frame_analyses.append(VideoFrameAnalysis(
                    frame_number=idx + 1,
                    timestamp_seconds=t,
                    frame_hash=res.perceptual_hash,
                    is_suspicious=is_susp,
                    ai_score=round(float(frame_ai), 3),
                    ml_ai_probability=local_p if local_p is not None else se_p,
                    artifacts=artifacts,
                ))

            temporal_score = 1.0
            shimmer_boost = 0.0
            if len(frame_hashes) > 1:
                distances = [hamming_distance(frame_hashes[i], frame_hashes[i + 1]) for i in range(len(frame_hashes) - 1)]
                avg_distance = float(np.mean(distances)) if distances else 0.0
                temporal_score = max(0.0, 1.0 - (avg_distance / 40.0))
                if hp_flicker and shimmer_diffs:
                    # High-frequency flicker relative to coarse structural change indicates generative temporal shimmer
                    mean_hp = float(np.mean(hp_flicker))
                    mean_struct = float(np.mean(shimmer_diffs)) + 1e-4
                    if mean_hp / mean_struct > 0.55 and mean_hp > 0.018:
                        shimmer_boost = 0.08

            audio_boost, audio_note = (self._analyze_audio_track(tmp_video_path) if meta.get("has_audio") else (0.0, None))
            flow_boost = 0.06 if (flow_spike_ratios and float(np.mean(flow_spike_ratios)) > 6.5) else 0.0

            mean_ai = float(np.mean(ai_probs)) if ai_probs else 0.25
            k = max(1, len(ai_probs) // 3) if ai_probs else 1
            top_k_ai = float(np.mean(sorted(ai_probs, reverse=True)[:k])) if ai_probs else mean_ai
            suspicious_ratio = (len(suspicious_times) / len(frame_analyses)) if frame_analyses else 0.0

            # Compound confidence when nearly every sampled frame consistently confirms AI across the clip
            unanimity_boost = 0.0
            if suspicious_ratio >= 0.85 and mean_ai >= 0.75:
                unanimity_boost = min(0.14, (mean_ai - 0.68) * 0.45)

            combined_video_ai = 0.65 * mean_ai + 0.35 * top_k_ai + shimmer_boost + flow_boost + audio_boost + unanimity_boost

            ai_tags = meta.get("ai_generator_tags") or []
            cam_tags = meta.get("camera_hardware_tags") or []
            if ai_tags:
                combined_video_ai = max(combined_video_ai, 0.94)
            elif cam_tags and mean_ai < 0.40:
                combined_video_ai = max(0.03, combined_video_ai - 0.07)

            combined_video_ai = min(0.995, max(0.02, combined_video_ai))
            model_summary = (
                f"Sightengine Keyframes (genai,deepfake) + {ml_model_used}"
                if se_used_on_frames and ml_model_used
                else ("Sightengine Keyframes (genai,deepfake)" if se_used_on_frames else (ml_model_used or "SignalForensicsOnly"))
            )

            if combined_video_ai >= 0.58 or suspicious_ratio >= 0.40:
                overall_verdict = "AI-Generated"
                conf = combined_video_ai
            elif combined_video_ai >= 0.42:
                overall_verdict = "Inconclusive"
                conf = round(max(combined_video_ai, 1.0 - combined_video_ai), 3)
            else:
                overall_verdict = "Human"
                conf = round(1.0 - combined_video_ai, 3)

            key_findings = [
                f"Sampled {len(frame_analyses)} lossless keyframes across {round(duration, 2)}s ({meta['resolution']}); mean frame AI {mean_ai * 100:.1f}%, peak-frame avg {top_k_ai * 100:.1f}%.",
                f"Inter-frame temporal stability measured {temporal_score * 100:.1f}% across consecutive frame hashes.",
                (
                    f"Flagged {len(suspicious_times)} frame timestamp(s) with elevated AI likelihood: {', '.join(f'{t}s' for t in suspicious_times[:6])}."
                    if suspicious_times
                    else "No individual sampled frames crossed the synthetic threshold."
                ),
            ]
            if ai_tags:
                key_findings.append(f"Container metadata references AI video generator: {', '.join(ai_tags[:3])}.")
            elif cam_tags:
                key_findings.append(f"Hardware camera metadata present in container ({', '.join(cam_tags[:3])}).")
            if flow_boost > 0:
                key_findings.append("Dense optical-flow analysis detected localized inter-frame warp spikes consistent with face-swap or generative motion.")
            if shimmer_boost > 0:
                key_findings.append("Detected elevated high-frequency inter-frame shimmer typical of diffusion video synthesis.")
            if audio_note:
                key_findings.append(audio_note)

            return VideoForensicResult(
                duration_seconds=round(duration, 2),
                resolution=meta["resolution"],
                total_frames_estimated=int(duration * 30),
                frames_sampled_count=len(frame_analyses),
                sampling_interval_seconds=interval_seconds,
                overall_verdict=overall_verdict,
                average_ai_confidence=round(combined_video_ai, 3),
                ai_probability=round(combined_video_ai, 3),
                confidence_score=round(float(conf), 3),
                ml_model_used=model_summary,
                suspicious_timestamps=suspicious_times,
                sampled_frames_analysis=frame_analyses,
                temporal_consistency_score=round(temporal_score, 3),
                exact_sha256=video_sha256,
                key_findings=key_findings,
                limitations=[
                    "Video authenticity analysis was conducted on evenly sampled lossless frames.",
                    "Short splice edits strictly between sampled timestamps may not be captured.",
                    "Heavy social-media recompression (H.264/H.265) can soften fine generative textures.",
                ],
                analysis_timestamp=datetime.now(timezone.utc)
            )
        finally:
            if os.path.exists(tmp_video_path):
                try:
                    os.remove(tmp_video_path)
                except Exception:
                    pass


video_analyzer = VideoForensicAnalyzer()
