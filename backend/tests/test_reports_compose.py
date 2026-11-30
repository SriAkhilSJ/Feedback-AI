"""Composition: six sections from a payload, no database (BR11.3–BR11.12)."""

from app.core.session import Session
from app.services.reports import compose


def _session():
    return Session(
        user_id="u1",
        email="owner@alpha.test",
        workspace_id="ws-a",
        workspace_slug="alpha-coffee",
        workspace_name="Alpha Coffee",
        role="owner",
    )


def _payload(**overrides):
    payload = {
        "runId": "run-1a2b3c4d5e6f7890",
        "startedAt": "2026-01-01T00:00:00+00:00",
        "finishedAt": "2026-01-01T00:05:00+00:00",
        "previousRunId": "run-0000aaaa1111bbbb",
        "metrics": {
            "csat": 62.5,
            "nps": 25.0,
            "sentiment": 0.1234,
            "records": 8,
            "positive": 5,
            "negative": 2,
            "neutral": 1,
            "csatIsProxy": True,
            "npsIsProxy": True,
        },
        "loved": [
            {"themeId": "thm-1", "title": "Fast support", "category": "Support",
             "polarity": "loved", "mentionCount": 4, "meanIntensity": 0.8321},
        ],
        "complained": [
            {"themeId": "thm-2", "title": "Slow checkout", "category": "Delivery",
             "polarity": "complained", "mentionCount": 3, "meanIntensity": 0.42444},
        ],
        "recommendations": [
            {"recommendationId": "rec-1", "themeId": "thm-2", "action": "Speed up checkout",
             "evidence": "3 mentions", "status": "open"},
        ],
        "trends": [
            {"themeLabel": "Slow checkout", "direction": "up", "deltaPercent": 12.5,
             "computedAt": "2026-01-01T00:05:00+00:00"},
            {"themeLabel": "Fast support", "direction": "down", "deltaPercent": -4.0,
             "computedAt": "2026-01-01T00:05:00+00:00"},
        ],
        "counts": {"filesRead": 2, "rowsImported": 10, "rowsSkipped": 1, "duplicatesSkipped": 2},
        "files": [
            {"name": "a.csv", "outcome": "read", "rowsImported": 6, "rowsSkipped": 0, "reason": None},
            {"name": "b.csv", "outcome": "partial", "rowsImported": 4, "rowsSkipped": 1, "reason": "bad row"},
        ],
        "empty": False,
        "message": None,
    }
    payload.update(overrides)
    return payload


def _compose(**overrides):
    return compose.compose(
        _payload(**overrides),
        _session(),
        threshold=2,
        record_count=1200,
        date_from="2025-12-01T00:00:00+00:00",
        date_to="2026-01-01T00:00:00+00:00",
        generated_at="2026-01-02T09:00:00Z",
    )


def test_the_six_sections_are_present_in_order():
    facts = _compose()

    assert [section.key for section in facts.sections] == [
        "summary",
        "satisfaction",
        "loved",
        "complained",
        "recommendations",
        "trends",
    ]
    assert all(section.title.startswith(str(index)) for index, section in enumerate(facts.sections, start=1))


def test_a_per_file_row_carries_three_facts_plus_its_label():
    summary = _compose().by_key("summary")
    file_facts = [fact for fact in summary.facts if fact.item.startswith("file_")]

    assert len(file_facts) == 6  # two files x three items
    assert {fact.label for fact in file_facts} == {"a.csv", "b.csv"}


def test_a_null_figure_prints_n_a_and_never_zero():
    facts = _compose(metrics={"csat": None, "nps": None, "sentiment": None, "records": 0,
                              "positive": 0, "negative": 0, "neutral": 0,
                              "csatIsProxy": True, "npsIsProxy": True})
    satisfaction = facts.by_key("satisfaction")
    csat = next(fact for fact in satisfaction.facts if fact.item == "csat")

    assert compose.format_figure("csat", csat.value, "%") == compose.NOT_MEASURED
    assert "0" not in compose.format_figure("csat", csat.value, "%")


def test_a_neutral_only_run_prints_a_real_zero():
    facts = _compose(metrics={"csat": 0.0, "nps": 0.0, "sentiment": 0.0, "records": 3,
                              "positive": 0, "negative": 0, "neutral": 3,
                              "csatIsProxy": True, "npsIsProxy": True})
    csat = next(fact for fact in facts.by_key("satisfaction").facts if fact.item == "csat")

    assert compose.format_figure("csat", csat.value, "%") == "0.0%"


def test_three_trend_branches_are_three_sentences():
    first = _compose(previousRunId=None).by_key("trends")
    none_changed = _compose(trends=[]).by_key("trends")
    absent = compose.compose(
        {key: value for key, value in _payload().items() if key != "previousRunId"},
        _session(),
        threshold=2,
    ).by_key("trends")

    assert first.empty_case == "This is the first completed run, so there is nothing to compare."
    assert none_changed.empty_case == "No theme changed frequency against the previous run."
    assert absent.empty_case == "No trend change to report."


def test_a_recommendation_takes_its_theme_title_from_the_complaint_view():
    facts = _compose()
    recommendation = facts.by_key("recommendations").facts[0]

    assert recommendation.label == "Slow checkout"
    assert recommendation.value == "Speed up checkout"


def test_a_recommendation_with_no_matching_theme_says_so():
    facts = _compose(complained=[])
    recommendation = facts.by_key("recommendations").facts[0]

    assert recommendation.label == "theme no longer in this run"


def test_trends_are_ordered_by_absolute_change():
    facts = _compose()
    labels = [fact.label for fact in facts.by_key("trends").facts]

    assert labels == ["Slow checkout", "Fast support"]


def test_an_empty_section_prints_its_own_sentence():
    facts = _compose(loved=[])

    assert facts.by_key("loved").facts == []
    assert "threshold of 2 mentions" in facts.by_key("loved").empty_case


def test_precision_is_the_sources_not_float_repr():
    facts = _compose()
    satisfaction = {fact.item: fact for fact in facts.by_key("satisfaction").facts}

    assert compose.format_figure("meanIntensity", 0.4244444444444444) == "0.42"
    assert compose.format_figure("sentiment", 0.1234) == "0.123"
    assert compose.format_figure("deltaPercent", 12.5) == "+12.5"
    assert compose.format_figure("nps", 25.0) == "25.0"


def test_the_derivation_constants_name_the_code_that_computes_the_figure():
    facts = _compose()
    csat = next(fact for fact in facts.by_key("satisfaction").facts if fact.item == "csat")

    assert "metrics.csat_percent" in (csat.note or "")


def test_fact_count_covers_every_section():
    facts = _compose()

    assert facts.fact_count == sum(len(section.facts) for section in facts.sections)
    assert facts.fact_count > 20
