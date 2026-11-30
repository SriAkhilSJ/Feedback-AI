"""Themes: grouping, polarity, ranking, threshold and stable identity (BR5)."""

from app.services import themes
from app.services.themes import (
    build_themes,
    recommendations_for,
    theme_id_for,
    title_for,
    visible_themes,
)


def _row(feedback_id: str, sentiment: str, score: float, category: str, phrase: str) -> dict:
    return {
        "feedback_id": feedback_id,
        "sentiment": sentiment,
        "sentiment_score": score,
        "category": category,
        "key_phrase": phrase,
    }


def test_records_group_by_category_topic_and_polarity():
    rows = [
        _row("fb-1", "negative", -0.8, "Support", "slow reply"),
        _row("fb-2", "negative", -0.6, "Support", "Slow reply"),
        _row("fb-3", "negative", -0.9, "Support", "late delivery"),
    ]

    built = build_themes("ws-a", rows)

    assert len(built) == 2
    assert built[0]["mentionCount"] == 2
    assert built[0]["title"] == "Slow reply"
    assert built[0]["polarity"] == "complained"


def test_a_record_without_a_key_phrase_groups_under_its_category():
    built = build_themes("ws-a", [_row("fb-1", "negative", -0.5, "Billing", "")])

    assert built[0]["title"] == "General Billing feedback"


def test_neutral_records_join_no_theme():
    built = build_themes(
        "ws-a",
        [
            _row("fb-1", "neutral", 0.0, "Support", "fine"),
            _row("fb-2", "positive", 0.7, "Support", "helpful"),
        ],
    )

    assert len(built) == 1
    assert built[0]["polarity"] == "loved"


def test_ranking_is_count_then_intensity_then_title():
    rows = [
        _row("fb-1", "negative", -0.2, "Support", "a small thing"),
        _row("fb-2", "negative", -0.9, "Support", "the painful thing"),
        _row("fb-3", "negative", -0.9, "Support", "aaa repeated"),
        _row("fb-4", "negative", -0.9, "Support", "aaa repeated"),
    ]

    built = build_themes("ws-a", rows)

    assert [theme["title"] for theme in built] == [
        "Aaa repeated",
        "The painful thing",
        "A small thing",
    ]


def test_equal_counts_and_intensities_break_ties_alphabetically():
    built = build_themes(
        "ws-a",
        [
            _row("fb-1", "negative", -0.5, "Support", "zebra issue"),
            _row("fb-2", "negative", -0.5, "Support", "Alpha issue"),
        ],
    )

    assert [theme["title"] for theme in built] == ["Alpha issue", "Zebra issue"]


def test_the_threshold_keeps_themes_with_at_least_two_mentions():
    built = build_themes(
        "ws-a",
        [
            _row("fb-1", "negative", -0.8, "Support", "slow reply"),
            _row("fb-2", "negative", -0.7, "Support", "slow reply"),
            _row("fb-3", "negative", -0.9, "Delivery", "late parcel"),
        ],
    )

    visible = visible_themes(built, 2)

    assert [theme["title"] for theme in visible] == ["Slow reply"]


def test_theme_identity_is_stable_and_workspace_scoped():
    first = theme_id_for("ws-a", "loved", "Slow reply")
    second = theme_id_for("ws-a", "loved", "Slow reply")

    assert first == second
    assert first.startswith("thm-")
    assert theme_id_for("ws-b", "loved", "Slow reply") != first


def test_a_loved_and_a_complained_theme_with_one_title_get_two_ids():
    loved = theme_id_for("ws-a", "loved", "Slow")
    complained = theme_id_for("ws-a", "complained", "Slow")

    assert loved != complained


def test_one_title_in_two_categories_gets_two_ids():
    """The identity is the whole grouping key, not just the title (BR5.1, BR5.4)."""
    support = theme_id_for("ws-a", "complained", "Slow", "Support")
    delivery = theme_id_for("ws-a", "complained", "Slow", "Delivery")

    assert support != delivery


def test_grouping_never_puts_two_polarities_under_one_identity():
    built = build_themes(
        "ws-a",
        [
            _row("fb-1", "negative", -0.8, "Support", "slow"),
            _row("fb-2", "positive", 0.8, "Support", "slow"),
        ],
    )

    assert [theme["title"] for theme in built] == ["Slow", "Slow"]
    assert len({theme["themeId"] for theme in built}) == 2


def test_identity_does_not_depend_on_the_process_hash_seed():
    # The identifier is a content hash over the whole grouping key, so it is the
    # same in every process; hash() would differ per run.
    expected = __import__("hashlib").md5(
        b"ws-a:loved:support:general support feedback"
    ).hexdigest()[:16]
    assert theme_id_for("ws-a", "loved", "General Support feedback", "Support") == f"thm-{expected}"


def test_titles_are_built_from_the_topic_and_trimmed():
    assert title_for("Product", "  broken checkout. ") == "Broken checkout"
    assert title_for("Product", None) == "General Product feedback"


def test_one_recommendation_per_complaint_theme_in_rank_order():
    built = build_themes(
        "ws-a",
        [
            _row("fb-1", "negative", -0.8, "Support", "slow reply"),
            _row("fb-2", "negative", -0.7, "Support", "slow reply"),
            _row("fb-3", "positive", 0.9, "Support", "kind agent"),
            _row("fb-4", "positive", 0.9, "Support", "kind agent"),
        ],
    )

    actions = recommendations_for(built)

    assert len(actions) == 1
    assert "Slow reply" in actions[0]["action"]
    assert "2 negative mention" in actions[0]["evidence"]


def test_the_two_views_are_split_without_losing_either():
    built = build_themes(
        "ws-a",
        [
            _row("fb-1", "negative", -0.8, "Support", "slow"),
            _row("fb-2", "positive", 0.8, "Support", "fast"),
        ],
    )

    views = themes.split_views(built)

    assert len(views["complained"]) == 1
    assert len(views["loved"]) == 1


def test_two_polarities_of_one_title_are_persisted_as_two_rows(fake_db, owner_session):
    """The identity fix, end to end: one title, two polarities, two rows (BR5.4)."""
    from app.services import runs as runs_service
    from conftest import WORKSPACE_A

    fake_db.rows("analysis_results").extend(
        [
            {
                "id": "ar-1",
                "workspace_id": WORKSPACE_A,
                "feedback_id": "fb-1",
                "run_id": "run-1",
                "sentiment": "negative",
                "sentiment_score": -0.8,
                "category": "Support",
                "key_phrase": "slow",
            },
            {
                "id": "ar-2",
                "workspace_id": WORKSPACE_A,
                "feedback_id": "fb-2",
                "run_id": "run-1",
                "sentiment": "positive",
                "sentiment_score": 0.8,
                "category": "Support",
                "key_phrase": "slow",
            },
        ]
    )

    built = build_themes(WORKSPACE_A, _results(fake_db, WORKSPACE_A))
    runs_service._persist_insights(fake_db, owner_session, "run-1", "2026-01-01T00:00:00+00:00")

    persisted = fake_db.rows("themes")

    assert len({theme["themeId"] for theme in built}) == 2
    assert len(persisted) == 2, "one primary key per polarity, not one shared by both"
    assert {row["polarity"] for row in persisted} == {"loved", "complained"}
    assert {row["title"] for row in persisted} == {"Slow"}
    assert len({row["id"] for row in persisted}) == 2


def test_recommendations_are_ranked_even_when_handed_an_unordered_list():
    """BR5.6 order is the theme rank, not whatever order the list arrived in."""
    built = build_themes(
        "ws-a",
        [
            _row("fb-1", "negative", -0.4, "Billing", "double charged"),
            _row("fb-2", "negative", -0.4, "Billing", "double charged"),
            _row("fb-3", "negative", -0.4, "Billing", "double charged"),
            _row("fb-4", "negative", -0.6, "Support", "slow reply"),
            _row("fb-5", "negative", -0.6, "Support", "slow reply"),
            _row("fb-6", "negative", -0.9, "Delivery", "late parcel"),
        ],
    )

    actions = recommendations_for(list(reversed(built)))

    titles = [action["action"].split('"')[1] for action in actions]
    assert titles == ["Double charged", "Slow reply", "Late parcel"]


def test_a_complaint_theme_below_the_threshold_gets_no_recommendation(fake_db, owner_session):
    """BR5.6 covers the complaint view: a hidden theme earns no action, and the
    surviving actions keep rank order rather than the table's id order."""
    from app.config import Settings
    from app.services import runs as runs_service
    from conftest import WORKSPACE_A

    fake_db.rows("analysis_results").extend(
        [
            {
                "id": f"ar-billing-{index}",
                "workspace_id": WORKSPACE_A,
                "feedback_id": f"fb-billing-{index}",
                "run_id": "run-1",
                "sentiment": "negative",
                "sentiment_score": -0.8,
                "category": "Billing",
                "key_phrase": "double charged",
            }
            for index in range(3)
        ]
        + [
            {
                "id": "ar-rare",
                "workspace_id": WORKSPACE_A,
                "feedback_id": "fb-rare",
                "run_id": "run-1",
                "sentiment": "negative",
                "sentiment_score": -0.9,
                "category": "Support",
                "key_phrase": "slow reply",
            }
        ]
    )

    runs_service._persist_insights(
        fake_db,
        owner_session,
        "run-1",
        "2026-01-01T00:00:00+00:00",
        Settings(THEME_MIN_MENTIONS=2),
    )

    actions = [row["action"] for row in fake_db.rows("recommendations")]

    assert len(actions) == 1, "the one-mention theme is hidden by the view, so it gets no action"
    assert "Double charged" in actions[0]


def _results(fake_db, workspace_id: str):
    return [
        {
            "feedback_id": row["feedback_id"],
            "sentiment": row["sentiment"],
            "sentiment_score": row["sentiment_score"],
            "category": row["category"],
            "key_phrase": row["key_phrase"],
        }
        for row in fake_db.rows("analysis_results")
        if row["workspace_id"] == workspace_id
    ]
