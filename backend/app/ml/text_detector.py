"""
AI Text & Document Detector combining:
1. Pretrained RoBERTa AI-Text Classifier (HuggingFace) when enabled & available.
2. Stylometric & statistical LLM features (burstiness, lexical diversity,
   n-gram entropy, and discourse-marker density) that work offline and on any length.
"""
import hashlib
import math
import re
import threading
from collections import Counter
from datetime import datetime, timezone
from typing import List, Optional, Tuple
import numpy as np
from app.core.config import settings
from app.schemas.forensics import TextForensicResult, TextSegmentScore

_AI_TEXT_TOKENS = ("chatgpt", "ai", "fake", "generated", "machine", "bot", "label_1")
_HUMAN_TEXT_TOKENS = ("human", "real", "label_0")

_COMMON_LLM_PHRASES = (
    "it is important to note",
    "it's important to note",
    "it is worth noting",
    "in today's digital",
    "in conclusion",
    "furthermore",
    "moreover",
    "additionally",
    "consequently",
    "nevertheless",
    "nonetheless",
    "comprehensive overview",
    "delve into",
    "tapestry of",
    "evolving landscape",
    "plays a crucial role",
    "serves as a testament",
    "on the other hand",
    "ultimately",
    "holistic approach",
    "paradigm shift",
    "foster innovation",
    "bridge the gap",
    "rapidly evolving",
    "actionable insights",
    "pivotal role",
    "key takeaway",
)

_MODERN_LLM_LEXICON = (
    "seamless",
    "seamlessly",
    "leverage",
    "leveraging",
    "streamline",
    "streamlining",
    "scalability",
    "framework",
    "frameworks",
    "ecosystem",
    "multifaceted",
    "transformative",
    "robust",
    "innovative",
    "stakeholders",
    "efficiency",
    "methodology",
    "empowering",
    "underscoring",
    "notably",
    "significantly",
    "specifically",
    "fundamentally",
    "essentially",
)

_HUMAN_CASUAL_MARKERS = (
    "turns out",
    "honestly",
    "pretty much",
    "kind of",
    "sort of",
    "okay so",
    "Wait",
    "though",
    "i guess",
    "i think",
    "i tried",
    "for me",
    "my ",
    "i'm ",
    "i've ",
    "don't",
    "didn't",
    "can't",
    "won't",
    "wasn't",
    "isn't",
)


class PretrainedTextAIDetector:
    def __init__(self):
        self._lock = threading.Lock()
        self._pipelines: List[Tuple[str, object]] = []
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
            loaded: List[Tuple[str, object]] = []
            try:
                from transformers import pipeline
                for model_id in (settings.AI_TEXT_MODEL_ID, settings.AI_TEXT_SECONDARY_MODEL_ID):
                    if not model_id or any(m == model_id for m, _ in loaded):
                        continue
                    try:
                        pipe = pipeline(
                            "text-classification",
                            model=model_id,
                            device=-1,
                            truncation=True,
                            max_length=512,
                        )
                        loaded.append((model_id, pipe))
                    except Exception:
                        continue
            except Exception:
                loaded = []

            self._pipelines = loaded
            if loaded:
                self._model_id = " + ".join(m for m, _ in loaded)
                return True
            self._model_id = None
            return False

    def _parse_output_item(self, res) -> Optional[float]:
        try:
            ai_prob = 0.0
            human_prob = 0.0
            for item in res:
                label = str(item.get("label", "")).lower()
                score = float(item.get("score", 0.0))
                if any(t in label for t in _AI_TEXT_TOKENS):
                    ai_prob = max(ai_prob, score)
                elif any(t in label for t in _HUMAN_TEXT_TOKENS):
                    human_prob = max(human_prob, score)
            if ai_prob == 0.0 and human_prob > 0.0:
                ai_prob = 1.0 - human_prob
            elif ai_prob + human_prob > 0.0:
                ai_prob = ai_prob / (ai_prob + human_prob)
            return float(ai_prob)
        except Exception:
            return None

    def _score_single(self, pipe, text: str) -> Optional[float]:
        try:
            res = pipe(text[:2000], top_k=2)
            return self._parse_output_item(res)
        except Exception:
            return None

    def predict_batch_ensemble(self, texts: List[str]) -> Tuple[List[List[float]], Optional[str]]:
        """Score all text segments in one batched pass per RoBERTa model."""
        if not texts or not self._ensure_loaded() or not self._pipelines:
            return [[] for _ in texts], None
        trimmed = [t[:2000] for t in texts]
        per_chunk: List[List[float]] = [[] for _ in texts]
        for _, pipe in self._pipelines:
            try:
                batch_out = pipe(trimmed, batch_size=len(trimmed), top_k=2)
                if len(trimmed) == 1 and isinstance(batch_out, list) and batch_out and isinstance(batch_out[0], dict):
                    batch_out = [batch_out]
                for i, out in enumerate(batch_out):
                    p = self._parse_output_item(out)
                    if p is not None:
                        per_chunk[i].append(p)
            except Exception:
                continue
        return per_chunk, self._model_id

    def predict_chunk_ensemble(self, text: str) -> Tuple[List[float], Optional[str]]:
        if not text.strip() or not self._ensure_loaded() or not self._pipelines:
            return [], None
        scores: List[float] = []
        for _, pipe in self._pipelines:
            p = self._score_single(pipe, text)
            if p is not None:
                scores.append(p)
        return scores, self._model_id

    def predict_chunk(self, text: str) -> Tuple[Optional[float], Optional[str]]:
        scores, model_id = self.predict_chunk_ensemble(text)
        if not scores:
            return None, None
        return round(float(np.mean(scores)), 4), model_id


pretrained_text_detector = PretrainedTextAIDetector()


class CausalLMPerplexityScorer:
    """Computes genuine Causal-LM perplexity & GLTR top-K token predictability."""

    def __init__(self):
        self._lock = threading.Lock()
        self._tokenizer = None
        self._model = None
        self._load_attempted = False

    def _ensure_loaded(self) -> bool:
        if not settings.ENABLE_ML_MODELS:
            return False
        if self._model is not None:
            return True
        if self._load_attempted:
            return False

        with self._lock:
            if self._model is not None:
                return True
            if self._load_attempted:
                return False
            self._load_attempted = True
            try:
                from transformers import AutoTokenizer, AutoModelForCausalLM
                model_id = settings.AI_TEXT_CAUSAL_MODEL_ID
                self._tokenizer = AutoTokenizer.from_pretrained(model_id)
                self._model = AutoModelForCausalLM.from_pretrained(model_id)
                self._model.eval()
                return True
            except Exception:
                self._tokenizer = None
                self._model = None
                return False

    def score_text(self, text: str) -> Optional[Tuple[float, float, float]]:
        """Return (perplexity, top10_fraction, top50_fraction) or None if unavailable/too short."""
        if not self._ensure_loaded() or self._model is None or self._tokenizer is None:
            return None
        try:
            import torch
            enc = self._tokenizer(text[:3000], return_tensors="pt", truncation=True, max_length=512)
            ids = enc["input_ids"]
            if ids.shape[1] < 12:
                return None
            with torch.no_grad():
                logits = self._model(ids).logits[:, :-1, :]
                targets = ids[:, 1:]
                loss = torch.nn.functional.cross_entropy(
                    logits.reshape(-1, logits.size(-1)),
                    targets.reshape(-1),
                )
                ppl = math.exp(min(loss.item(), 10.0))
                probs = torch.softmax(logits[0], dim=-1)
                target_probs = probs[torch.arange(targets.size(1)), targets[0]].unsqueeze(-1)
                ranks = (probs >= target_probs).sum(dim=-1)
                top10 = float((ranks <= 10).float().mean().item())
                top50 = float((ranks <= 50).float().mean().item())
            return round(ppl, 2), round(top10, 3), round(top50, 3)
        except Exception:
            return None


causal_perplexity_scorer = CausalLMPerplexityScorer()


class TextForensicAnalyzer:
    def _split_sentences(self, text: str) -> List[str]:
        parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
        return [p.strip() for p in parts if len(p.strip()) >= 8]

    def _stylometric_score(self, text: str, sentences: List[str], tokens: List[str]) -> Tuple[float, float, float, List[str]]:
        if not tokens:
            return 0.5, 0.5, 0.0, []

        # 1. Burstiness (variance of sentence lengths; low variance = AI-like uniformity)
        sent_lengths = [len(re.findall(r"\b\w+\b", s)) for s in sentences] or [len(tokens)]
        mean_len = float(np.mean(sent_lengths))
        std_len = float(np.std(sent_lengths))
        burstiness = min(1.0, (std_len / (mean_len + 1e-6)))

        # 2. Type-token ratio & hapax legomena ratio
        ttr = len(set(tokens)) / float(len(tokens))

        # 3. LLM discourse marker + modern lexicon density
        lower_text = text.lower()
        hits = [phrase for phrase in _COMMON_LLM_PHRASES if phrase in lower_text]
        modern_hits = [w for w in _MODERN_LLM_LEXICON if re.search(rf"\b{re.escape(w)}\b", lower_text)]
        human_cues = [cue for cue in _HUMAN_CASUAL_MARKERS if cue.lower() in lower_text]

        # 4. Sentence-opener regularity & participial clause cadence
        openers = [s.split()[0].lower().rstrip(",") for s in sentences if s.split()]
        repeated_adverb_openers = sum(1 for o in openers if o.endswith("ly") or o in ("furthermore", "moreover", "additionally", "consequently", "however", "therefore", "overall"))
        participial_clauses = len(re.findall(r",\s+(?:highlighting|ensuring|enabling|underscoring|demonstrating|facilitating|empowering|allowing)\b", lower_text))

        # 5. Word unigram entropy
        counts = Counter(tokens)
        total = float(len(tokens))
        entropy = -sum((c / total) * math.log2(c / total) for c in counts.values())

        score = 0.24
        if len(sentences) >= 3 and burstiness < 0.36:
            score += 0.24
        elif len(sentences) >= 4 and burstiness < 0.44:
            score += 0.14
        elif len(sentences) >= 4 and burstiness > 0.60:
            score -= 0.14

        if len(hits) >= 3:
            score += 0.34
        elif len(hits) >= 1:
            score += 0.18

        if len(modern_hits) >= 5:
            score += 0.24
        elif len(modern_hits) >= 3:
            score += 0.16
        elif len(modern_hits) >= 2:
            score += 0.08

        if repeated_adverb_openers >= 2 or participial_clauses >= 2:
            score += 0.12

        if 6.5 <= entropy <= 9.2 and len(tokens) > 80 and ttr < 0.62:
            score += 0.10

        # Asymmetric markdown/bullet structure
        bullet_lines = len(re.findall(r"^\s*(?:[-*]|\d+\.)\s+", text, flags=re.MULTILINE))
        if bullet_lines >= 4:
            score += 0.08

        # Human authenticity counter-signals (contractions, informal first-person, varied rhythm)
        if len(human_cues) >= 3:
            score -= 0.22
        elif len(human_cues) >= 1:
            score -= 0.10

        combined_hits = hits + [w for w in modern_hits if w not in hits][:4]
        return min(max(score, 0.05), 0.96), round(burstiness, 3), round(ttr, 3), combined_hits

    def analyze(self, text: str, use_ml: bool = True) -> TextForensicResult:
        clean_text = text.strip()
        sha256 = hashlib.sha256(clean_text.encode("utf-8", errors="ignore")).hexdigest()
        tokens = re.findall(r"\b[a-zA-Z0-9']+\b", clean_text.lower())
        sentences = self._split_sentences(clean_text)

        stat_score, burstiness, ttr, hits = self._stylometric_score(clean_text, sentences, tokens)

        # Split into segments (~400-800 chars) for neural classifier & UI highlight breakdown
        chunks: List[str] = []
        current = ""
        for sent in sentences or [clean_text]:
            if len(current) + len(sent) + 1 > 650 and current:
                chunks.append(current.strip())
                current = sent
            else:
                current = f"{current} {sent}".strip()
        if current:
            chunks.append(current.strip())
        chunks = chunks[:8]

        ml_scores: List[float] = []
        per_model_scores: List[List[float]] = []
        ml_model_id: Optional[str] = None
        segments: List[TextSegmentScore] = []

        batch_chunk_models, used_id = (
            pretrained_text_detector.predict_batch_ensemble(chunks)
            if use_ml
            else ([[] for _ in chunks], None)
        )
        if used_id:
            ml_model_id = used_id

        for idx, ch in enumerate(chunks):
            chunk_models = batch_chunk_models[idx] if idx < len(batch_chunk_models) else []
            if chunk_models:
                for m_idx, m_val in enumerate(chunk_models):
                    while len(per_model_scores) <= m_idx:
                        per_model_scores.append([])
                    per_model_scores[m_idx].append(m_val)

                c_max, c_min = max(chunk_models), min(chunk_models)
                if len(chunk_models) >= 2 and c_max >= 0.80 and (c_min >= 0.65 or stat_score >= 0.65):
                    chunk_ml = 0.60 * c_max + 0.40 * float(np.mean(chunk_models))
                elif len(chunk_models) >= 2 and c_min < 0.25 and stat_score < 0.35:
                    chunk_ml = 0.80 * c_min + 0.20 * c_max
                else:
                    chunk_ml = float(np.mean(chunk_models))
                ml_scores.append(chunk_ml)
                seg_prob = 0.78 * chunk_ml + 0.22 * stat_score
            else:
                seg_prob = stat_score

            label = "ai" if seg_prob >= 0.65 else ("mixed" if seg_prob >= 0.45 else "human")
            segments.append(
                TextSegmentScore(
                    index=idx + 1,
                    excerpt=ch[:240] + ("..." if len(ch) > 240 else ""),
                    ai_probability=round(seg_prob, 3),
                    label=label,
                )
            )

        ml_avg = round(float(np.mean(ml_scores)), 4) if ml_scores else None
        if ml_scores and per_model_scores:
            model_means = [float(np.mean(ms)) for ms in per_model_scores if ms]
            if len(model_means) >= 2:
                m_max, m_min = max(model_means), min(model_means)
                if m_max >= 0.80 and (m_min >= 0.65 or stat_score >= 0.65):
                    combined_ai = round(min(0.98, 0.50 * m_max + 0.30 * float(np.mean(model_means)) + 0.20 * stat_score), 3)
                elif m_min < 0.25 and stat_score < 0.35:
                    combined_ai = round(max(0.03, 0.45 * m_min + 0.40 * stat_score + 0.15 * m_max), 3)
                else:
                    combined_ai = round(0.68 * float(np.mean(model_means)) + 0.32 * stat_score, 3)
            else:
                combined_ai = round(0.70 * model_means[0] + 0.30 * stat_score, 3)

            if len(hits) >= 4:
                combined_ai = round(max(combined_ai, 0.88), 3)
            elif len(hits) >= 3:
                combined_ai = round(max(combined_ai, 0.78), 3)
        else:
            combined_ai = round(stat_score, 3)

        need_ppl = use_ml and (not ml_scores or (0.22 < combined_ai < 0.78))
        ppl_metrics = causal_perplexity_scorer.score_text(clean_text) if need_ppl else None
        if ppl_metrics is not None:
            ppl_val, top10_ratio, top50_ratio = ppl_metrics
            if ppl_val <= 48.0:
                combined_ai = min(0.985, combined_ai + 0.14)
            elif ppl_val <= 72.0 and top10_ratio >= 0.56 and top50_ratio >= 0.72:
                combined_ai = min(0.985, combined_ai + 0.10)
            elif ppl_val >= 85.0 and top10_ratio <= 0.52 and len(hits) < 2:
                combined_ai = max(0.02, combined_ai - 0.14)
            combined_ai = round(combined_ai, 3)

        if len(tokens) < 25 and 0.35 <= combined_ai < 0.65 and len(hits) < 2:
            verdict = "Inconclusive"
            confidence = round(max(combined_ai, 1.0 - combined_ai), 3)
        elif combined_ai >= 0.58:
            verdict = "AI-Generated"
            confidence = combined_ai
        elif combined_ai >= 0.42:
            verdict = "Inconclusive"
            confidence = round(max(combined_ai, 1.0 - combined_ai), 3)
        else:
            verdict = "Human"
            confidence = round(1.0 - combined_ai, 3)

        key_findings: List[str] = [
            f"Analyzed {len(tokens)} words across {len(sentences)} sentences ({len(segments)} text segment(s)).",
        ]
        if ml_avg is not None:
            key_findings.append(
                f"Transformer classifier ({ml_model_id}) scored {ml_avg * 100:.1f}% AI likelihood across text segments."
            )
        if ppl_metrics is not None:
            ppl_val, top10_ratio, top50_ratio = ppl_metrics
            key_findings.append(
                f"Causal-LM perplexity measured {ppl_val:.1f} with {top10_ratio * 100:.0f}% top-10 predictable tokens (GLTR)."
            )
        if hits:
            key_findings.append(
                f"Detected {len(hits)} common LLM discourse marker(s): {', '.join(hits[:5])}."
            )
        else:
            key_findings.append("No common formulaic LLM transition phrases detected.")
        key_findings.append(
            f"Sentence-length burstiness is {burstiness:.2f} with lexical diversity (TTR) {ttr:.2f}."
        )

        limitations = [
            "Short snippets (< 50 words) have substantially higher false-positive and false-negative rates.",
            "Human text edited with grammar tools or formal templates can resemble LLM statistical patterns.",
            "Paraphrased AI outputs may reduce neural classifier confidence.",
        ]

        return TextForensicResult(
            verdict=verdict,
            confidence_score=round(float(confidence), 3),
            ai_probability=combined_ai,
            word_count=len(tokens),
            sentence_count=len(sentences),
            burstiness_score=burstiness,
            lexical_diversity=ttr,
            llm_pattern_hits=hits,
            ml_model_used=ml_model_id or "StylometricBurstinessAnalyzer",
            ml_ai_probability=ml_avg,
            segments=segments,
            exact_sha256=sha256,
            key_findings=key_findings,
            limitations=limitations,
            analysis_timestamp=datetime.now(timezone.utc),
        )


text_analyzer = TextForensicAnalyzer()
