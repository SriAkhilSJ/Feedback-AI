"""The three satisfaction figures (BR6.1–BR6.3).

All three are proxies derived from sentiment, and the response says so, because
a CSAT-derived-from-tone number presented as a surveyed rating would be a lie.
An empty set returns ``None`` for every figure, never ``0``: zero is a
measurement, absence is not.

CSAT = share of positive records.
NPS  = positive share − negative share, on a −100..+100 scale.
Sentiment score = mean of the record scores.
"""

from typing import Any, Dict, Iterable, List, Optional


def _ratio(part: int, total: int) -> Optional[float]:
    if total <= 0:
        return None
    return part / total


def csat_percent(positive: int, total: int) -> Optional[float]:
    """Positive share as a percentage, or None when there is nothing to measure."""
    ratio = _ratio(positive, total)
    return None if ratio is None else round(ratio * 100, 1)


def nps_score(positive: int, negative: int, total: int) -> Optional[float]:
    """Promoter share minus detractor share on a −100..+100 scale."""
    positive_ratio = _ratio(positive, total)
    negative_ratio = _ratio(negative, total)
    if positive_ratio is None or negative_ratio is None:
        return None
    return round(max(-100.0, min(100.0, (positive_ratio - negative_ratio) * 100)), 1)


def mean_score(scores: Iterable[float]) -> Optional[float]:
    """Mean of the record scores, or None when the set is empty."""
    values: List[float] = [float(score) for score in scores]
    if not values:
        return None
    return round(sum(values) / len(values), 3)


def compute_metrics(analysed: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute all three figures plus the counts they came from.

    ``csatIsProxy`` and ``npsIsProxy`` are part of the response so a surface
    cannot present either as a surveyed figure by accident.
    """
    rows = list(analysed)
    total = len(rows)
    positive = sum(1 for row in rows if row.get("sentiment") == "positive")
    negative = sum(1 for row in rows if row.get("sentiment") == "negative")
    neutral = sum(1 for row in rows if row.get("sentiment") == "neutral")

    return {
        "csat": csat_percent(positive, total),
        "nps": nps_score(positive, negative, total),
        "sentiment": mean_score(float(row.get("sentiment_score") or 0.0) for row in rows),
        "records": total,
        "positive": positive,
        "negative": negative,
        "neutral": neutral,
        "csatIsProxy": True,
        "npsIsProxy": True,
    }
