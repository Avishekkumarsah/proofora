import os
import subprocess
import tempfile
import json
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple
import numpy as np
from PIL import Image
import imageio_ffmpeg
from app.schemas.forensics import VideoForensicResult, VideoFrameAnalysis
from app.forensics.image_analyzer import image_analyzer
from app.fingerprinting.engine import compute_phash, hamming_distance


class VideoForensicAnalyzer:
    def __init__(self):
        self.ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    def get_video_metadata(self, video_path: str) -> Dict[str, Any]:
        """Extract duration, resolution, and stream metadata using ffprobe or ffmpeg info."""
        cmd = [self.ffmpeg_exe, "-i", video_path]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stderr = proc.stderr

        duration_sec = 0.0
        width = 1920
        height = 1080

        # Parse duration
        import re
        dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", stderr)
        if dur_match:
            hours, mins, secs = dur_match.groups()
            duration_sec = int(hours) * 3600 + int(mins) * 60 + float(secs)

        # Parse resolution
        res_match = re.search(r",\s*(\d{3,4})x(\d{3,4})", stderr)
        if res_match:
            width = int(res_match.group(1))
            height = int(res_match.group(2))

        return {
            "duration_seconds": max(duration_sec, 1.0),
            "resolution": f"{width}x{height}",
            "width": width,
            "height": height
        }

    def sample_frames(self, video_path: str, interval_seconds: float = 1.0, max_frames: int = 20) -> List[Tuple[float, str]]:
        """
        Extract frames at periodic intervals using FFmpeg.
        Returns list of (timestamp_seconds, frame_temp_path).
        """
        temp_dir = tempfile.mkdtemp(prefix="verity_video_")
        output_pattern = os.path.join(temp_dir, "frame_%04d.jpg")

        # Extract 1 frame per `interval_seconds`
        cmd = [
            self.ffmpeg_exe,
            "-y",
            "-i", video_path,
            "-vf", f"fps=1/{interval_seconds}",
            "-vframes", str(max_frames),
            "-q:v", "2",
            output_pattern
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        sampled_files = sorted([f for f in os.listdir(temp_dir) if f.endswith(".jpg")])
        results = []
        for i, fname in enumerate(sampled_files):
            t = round(i * interval_seconds, 2)
            results.append((t, os.path.join(temp_dir, fname)))

        return results

    def analyze(self, video_bytes: bytes, filename: str, interval_seconds: float = 1.0) -> VideoForensicResult:
        """
        Execute frame-based video authenticity analysis pipeline:
        1. Save temp video
        2. Probe metadata
        3. Sample keyframes
        4. Frame-by-frame forensic analysis
        5. Temporal consistency check
        """
        with tempfile.NamedTemporaryFile(suffix=os.path.splitext(filename)[1], delete=False) as tmp:
            tmp.write(video_bytes)
            tmp_video_path = tmp.name

        try:
            meta = self.get_video_metadata(tmp_video_path)
            duration = meta["duration_seconds"]
            sampled_frames = self.sample_frames(tmp_video_path, interval_seconds=interval_seconds, max_frames=20)

            frame_analyses: List[VideoFrameAnalysis] = []
            ai_scores: List[float] = []
            frame_hashes: List[str] = []
            suspicious_times: List[float] = []

            for idx, (t, fpath) in enumerate(sampled_frames):
                try:
                    with open(fpath, "rb") as f:
                        f_bytes = f.read()
                    res = image_analyzer.analyze(f_bytes, f"frame_{idx}.jpg")
                    is_susp = res.verdict in ["Likely AI-generated", "Possible manipulation"]
                    if is_susp:
                        suspicious_times.append(t)

                    frame_hashes.append(res.perceptual_hash)
                    ai_scores.append(res.confidence_score if is_susp else (1.0 - res.confidence_score))

                    artifacts = []
                    if res.frequency_analysis.high_frequency_drop:
                        artifacts.append("High-frequency spectral loss")
                    if res.frequency_analysis.checkerboard_grid_artifact_score > 2.5:
                        artifacts.append("Grid synthesis artifacts")
                    if res.ela_analysis.potential_tampering_detected:
                        artifacts.append("Compression error divergence")

                    frame_analyses.append(VideoFrameAnalysis(
                        frame_number=idx + 1,
                        timestamp_seconds=t,
                        frame_hash=res.perceptual_hash,
                        is_suspicious=is_susp,
                        ai_score=round(res.confidence_score, 3),
                        artifacts=artifacts
                    ))
                except Exception:
                    pass
                finally:
                    if os.path.exists(fpath):
                        try:
                            os.remove(fpath)
                        except Exception:
                            pass

            # Calculate temporal consistency between successive frames
            temporal_score = 1.0
            if len(frame_hashes) > 1:
                distances = []
                for i in range(len(frame_hashes) - 1):
                    d = hamming_distance(frame_hashes[i], frame_hashes[i + 1])
                    distances.append(d)
                # Unusually high jitter between adjacent 1-sec frames can indicate frame replacement or flicker
                avg_distance = float(np.mean(distances)) if distances else 0.0
                temporal_score = max(0.0, 1.0 - (avg_distance / 40.0))

            avg_ai = float(np.mean(ai_scores)) if ai_scores else 0.20
            suspicious_ratio = (len(suspicious_times) / len(frame_analyses)) if frame_analyses else 0.0

            if suspicious_ratio > 0.40 or avg_ai > 0.65:
                overall_verdict = "Likely AI-generated or manipulated video"
            elif suspicious_ratio > 0.15:
                overall_verdict = "Possible localized manipulation"
            else:
                overall_verdict = "No strong indicators detected in sampled frames"

            return VideoForensicResult(
                duration_seconds=round(duration, 2),
                resolution=meta["resolution"],
                total_frames_estimated=int(duration * 30),
                frames_sampled_count=len(frame_analyses),
                sampling_interval_seconds=interval_seconds,
                overall_verdict=overall_verdict,
                average_ai_confidence=round(avg_ai, 3),
                suspicious_timestamps=suspicious_times,
                sampled_frames_analysis=frame_analyses,
                temporal_consistency_score=round(temporal_score, 3),
                limitations=[
                    "Video authenticity analysis was conducted strictly on discrete sampled frames.",
                    "Frame sampling cannot detect short single-frame splice edits between sampling intervals.",
                    "Lossy H.264/H.265 compression alters high frequencies and can mask or induce artifacts."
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

