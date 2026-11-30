"""See how the configured provider groups one sample file, before a real run.

Classifies every usable row in a CSV and prints the three fields that decide
theme grouping, plus the resulting theme counts. Prints no record text.
"""

import argparse
from collections import Counter
from pathlib import Path

from app.config import settings
from app.services import themes
from app.services.analysis import build_provider
from app.services.intake import parse_csv
from app.services.masking import mask


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv")
    args = parser.parse_args()

    path = Path(args.csv)
    parsed = parse_csv(path.name, path.read_bytes())
    if not parsed.readable:
        print("file is not readable:", parsed.reason)
        return

    provider = build_provider(settings)
    rows = []
    try:
        for row in parsed.rows:
            answer = provider.classify(mask(row.text, None))
            rows.append(
                {
                    "feedback_id": f"row-{row.source_row}",
                    "sentiment": None,
                    "sentiment_score": answer["score"],
                    "category": answer["category"],
                    "key_phrase": answer["key_phrase"],
                }
            )
            print(
                f"row {row.source_row:>3}  score={answer['score']:>5}  "
                f"category={answer['category']:<10} phrase={answer['key_phrase']!r}"
            )
    finally:
        provider.close()

    for row in rows:
        row["sentiment"] = _sentiment(float(row["sentiment_score"]))
    built = themes.build_themes("ws-check", rows)
    print()
    print("themes the importer would build:")
    for theme in built:
        visible = "shown " if theme["mentionCount"] >= settings.THEME_MIN_MENTIONS else "hidden"
        print(
            f"  {visible} {theme['polarity']:<10} {theme['mentionCount']}x  "
            f"{theme['category']:<10} {theme['title']}"
        )
    counts = Counter(theme["polarity"] for theme in built)
    print()
    print("polarity counts:", dict(counts))


def _sentiment(score: float) -> str:
    band = settings.SENTIMENT_BAND
    if score >= band:
        return "positive"
    if score <= -band:
        return "negative"
    return "neutral"


if __name__ == "__main__":
    main()
