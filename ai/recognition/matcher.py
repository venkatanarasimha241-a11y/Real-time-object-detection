"""Conservative cosine-similarity face identity matcher."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np

from backend.models.domain import MatchStatus


@dataclass(frozen=True)
class GalleryEntry:
    """Registered identity record held in memory for fast similarity comparison."""

    person_id: str
    embedding: np.ndarray


@dataclass(frozen=True)
class MatchDecision:
    """Outcome of comparing a probe face embedding against registered embeddings."""

    person_id: Optional[str]
    confidence: float
    match_status: MatchStatus
    second_best_confidence: float = 0.0


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Compute cosine similarity in [-1.0, 1.0] between two 1D embeddings."""
    a = np.asarray(vec_a, dtype=np.float32).reshape(-1)
    b = np.asarray(vec_b, dtype=np.float32).reshape(-1)
    if a.shape != b.shape or a.size == 0:
        return 0.0
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom <= 1e-8:
        return 0.0
    return float(np.dot(a, b) / denom)


def match_embedding(
    probe: np.ndarray,
    gallery: List[GalleryEntry],
    match_threshold: float = 0.45,
    review_threshold: float = 0.34,
    ambiguity_margin: float = 0.04,
) -> MatchDecision:
    """Compare probe embedding against gallery using conservative thresholds.

    - Score >= match_threshold (and clearly separated from 2nd best if close) -> MATCHED
    - review_threshold <= Score < match_threshold (or ambiguous top-2) -> REVIEW_REQUIRED
    - Score < review_threshold -> UNRECOGNIZED
    """
    if not gallery:
        return MatchDecision(
            person_id=None,
            confidence=0.0,
            match_status=MatchStatus.UNRECOGNIZED,
        )

    probe_vec = np.asarray(probe, dtype=np.float32).reshape(-1)
    probe_norm = float(np.linalg.norm(probe_vec))
    if probe_norm <= 1e-8:
        return MatchDecision(
            person_id=None,
            confidence=0.0,
            match_status=MatchStatus.UNRECOGNIZED,
        )
    probe_unit = probe_vec / probe_norm

    scores: List[tuple[str, float]] = []
    for entry in gallery:
        if entry.embedding.shape != probe_unit.shape:
            continue
        score = float(np.dot(probe_unit, entry.embedding))
        scores.append((entry.person_id, score))

    if not scores:
        return MatchDecision(
            person_id=None,
            confidence=0.0,
            match_status=MatchStatus.UNRECOGNIZED,
        )

    scores.sort(key=lambda item: item[1], reverse=True)
    best_id, best_score = scores[0]
    second_score = scores[1][1] if len(scores) > 1 else 0.0
    clamped_conf = max(0.0, min(1.0, best_score))

    if best_score >= match_threshold:
        # Guard against near-tie ambiguity across different enrolled people
        if len(scores) > 1 and (best_score - second_score) < ambiguity_margin and second_score >= review_threshold:
            return MatchDecision(
                person_id=best_id,
                confidence=round(clamped_conf, 4),
                match_status=MatchStatus.REVIEW_REQUIRED,
                second_best_confidence=round(max(0.0, min(1.0, second_score)), 4),
            )
        return MatchDecision(
            person_id=best_id,
            confidence=round(clamped_conf, 4),
            match_status=MatchStatus.MATCHED,
            second_best_confidence=round(max(0.0, min(1.0, second_score)), 4),
        )

    if best_score >= review_threshold:
        return MatchDecision(
            person_id=best_id,
            confidence=round(clamped_conf, 4),
            match_status=MatchStatus.REVIEW_REQUIRED,
            second_best_confidence=round(max(0.0, min(1.0, second_score)), 4),
        )

    return MatchDecision(
        person_id=None,
        confidence=round(clamped_conf, 4),
        match_status=MatchStatus.UNRECOGNIZED,
        second_best_confidence=round(max(0.0, min(1.0, second_score)), 4),
    )
