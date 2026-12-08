"""Themes: grouping, polarity, ranking and stable identity (BR5.1–BR5.4, BR5.9).

A theme is one category, one primary topic and one polarity. The topic is the
record's first key phrase; a record with none groups under its category as
"General <category> feedback". Neutral records join no theme but still count in
the three satisfaction figures (BR4.5).

Identity is ``md5(workspace:polarity:title)`` so it survives a restart.
Polarity is part of the identity because grouping is by category, topic *and*
polarity: "slow support" loved and "slow support" complained are two themes
that would otherwise share one primary key, and every "General <category>
feedback" title collides between the two views. ``hash()`` is deliberately not
used: it is salted per process, so a theme's identity would change on every
deploy and its trend would restart from nothing.
"""

import hashlib
from typing import Any, Dict, Iterable, List, Optional, Tuple

from app.config import settings as default_settings


def theme_id_for(workspace_id: str, polarity: str, title: str, category: str = "") -> str:
    """Return the stable identifier for a theme (BR5.4).

    The identifier is the grouping key, not just the title: two categories can
    share a title ("Slow support" under Support and under Delivery), so leaving
    the category out would collapse them and break the upsert that persists both.
    """
    group = f"{workspace_id}:{polarity}:{category.casefold()}:{title.casefold()}"
    digest = hashlib.md5(group.encode("utf-8")).hexdigest()
    return f"thm-{digest[:16]}"


def polarity_for(sentiment: str) -> Optional[str]:
    """Map sentiment to a view: negative complains, positive loves, neutral joins neither."""
    if sentiment == "negative":
        return "complained"
    if sentiment == "positive":
        return "loved"
    return None


def title_for(category: str, key_phrase: Optional[str]) -> str:
    """Build a theme title from its category and primary topic (BR5.1)."""
    topic = " ".join((key_phrase or "").split()).strip(" .,-")
    if not topic:
        return f"General {category} feedback"
    return topic[:1].upper() + topic[1:]


def build_themes(
    workspace_id: str,
    analysed: Iterable[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Group analysed records into themes, ranked (BR5.1, BR5.2).

    Each theme carries its mention count, its mean absolute intensity and the
    mention list, so a view can open it without a second query.
    """
    grouped: Dict[Tuple[str, str, str], Dict[str, Any]] = {}

    for row in analysed:
        sentiment = row.get("sentiment", "neutral")
        polarity = polarity_for(sentiment)
        if polarity is None:
            continue

        category = row.get("category") or "Other"
        title = title_for(category, row.get("key_phrase"))
        topic = " ".join((row.get("key_phrase") or "").split()).casefold()
        key = (category.casefold(), topic, polarity)

        theme = grouped.get(key)
        if theme is None:
            theme = {
                "themeId": theme_id_for(workspace_id, polarity, title, category),
                "title": title,
                "category": category,
                "polarity": polarity,
                "mentionCount": 0,
                "intensities": [],
                "mentions": [],
            }
            grouped[key] = theme

        score = float(row.get("sentiment_score") or 0.0)
        theme["mentionCount"] += 1
        theme["intensities"].append(abs(score))
        theme["mentions"].append({"feedbackId": row.get("feedback_id"), "weight": abs(score)})

    themes: List[Dict[str, Any]] = []
    for theme in grouped.values():
        intensities = theme.pop("intensities")
        theme["meanIntensity"] = (
            round(sum(intensities) / len(intensities), 4) if intensities else 0.0
        )
        themes.append(theme)

    return rank_themes(themes)


def rank_themes(themes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Order by last-run mentions, then mean intensity, then title (BR5.2).

    The title tie-break keeps the order deterministic when two themes are equal
    on both counts.
    """
    return sorted(
        themes,
        key=lambda theme: (
            -int(theme.get("mentionCount", 0)),
            -float(theme.get("meanIntensity", 0.0)),
            str(theme.get("title", "")).casefold(),
        ),
    )


def visible_themes(
    themes: List[Dict[str, Any]],
    min_mentions: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Keep every theme at or above the mention threshold (BR5.3)."""
    floor = default_settings.THEME_MIN_MENTIONS if min_mentions is None else min_mentions
    return [theme for theme in themes if int(theme.get("mentionCount", 0)) >= floor]


def split_views(themes: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Return the two views with equal standing (BR5.9)."""
    return {
        "loved": [theme for theme in themes if theme.get("polarity") == "loved"],
        "complained": [theme for theme in themes if theme.get("polarity") == "complained"],
    }


def recommendations_for(themes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Emit one ranked action for every complaint theme (BR5.6).

    The caller passes the complaint view — ``split_views(visible_themes(...))``
    — so a theme the panel hides never gets an action. Ranking is applied here
    as well as by the caller: BR5.6 orders recommendations by their theme's rank,
    and repeating the sort means an unordered input cannot silently break it.

    The action names the theme and its evidence, so a reader can trace the
    recommendation back to the records that produced it.
    """
    actions: List[Dict[str, Any]] = []
    for theme in rank_themes([t for t in themes if t.get("polarity") == "complained"]):
        mentions = int(theme.get("mentionCount", 0))
        intensity = float(theme.get("meanIntensity", 0.0))
        mention_word = "mention" if mentions == 1 else "mentions"
        actions.append(
            {
                "themeId": theme["themeId"],
                # The action names the theme; the evidence carries the counts. The
                # two used to repeat each other ("6 customer(s) raised it." followed
                # by "6 negative mention(s)"), which read like a template and made a
                # phone-width row overflow its box.
                "action": f'Fix "{theme["title"]}" ({theme["category"]})',
                "evidence": (
                    f"{mentions} negative {mention_word} in the last run · "
                    f"mean intensity {intensity:.2f}"
                ),
            }
        )
    return actions
