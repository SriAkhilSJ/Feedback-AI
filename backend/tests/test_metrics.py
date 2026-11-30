"""The three satisfaction figures (BR6.1–BR6.3)."""

from app.services.metrics import compute_metrics, csat_percent, mean_score, nps_score


def _row(sentiment: str, score: float) -> dict:
    return {"sentiment": sentiment, "sentiment_score": score}


def test_csat_is_the_positive_share_as_a_percentage():
    assert csat_percent(3, 4) == 75.0
    assert csat_percent(0, 4) == 0.0


def test_nps_is_positive_share_minus_negative_share():
    assert nps_score(3, 1, 4) == 50.0
    assert nps_score(0, 4, 4) == -100.0
    assert nps_score(4, 0, 4) == 100.0


def test_mean_score_averages_the_records():
    assert mean_score([1.0, 0.0, -1.0]) == 0.0
    assert mean_score([0.5, 0.25]) == 0.375


def test_an_empty_set_reports_nothing_rather_than_zero():
    assert csat_percent(0, 0) is None
    assert nps_score(0, 0, 0) is None
    assert mean_score([]) is None

    metrics = compute_metrics([])

    assert metrics["csat"] is None
    assert metrics["nps"] is None
    assert metrics["sentiment"] is None
    assert metrics["records"] == 0
    assert metrics["csatIsProxy"] is True
    assert metrics["npsIsProxy"] is True


def test_all_three_figures_are_computed_together():
    rows = [_row("positive", 0.8), _row("positive", 0.6), _row("negative", -0.9), _row("neutral", 0.0)]

    metrics = compute_metrics(rows)

    assert metrics["csat"] == 50.0
    assert metrics["nps"] == 25.0
    assert metrics["sentiment"] == 0.125
    assert metrics["positive"] == 2
    assert metrics["negative"] == 1
    assert metrics["neutral"] == 1
