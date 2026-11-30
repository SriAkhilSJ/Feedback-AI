"""Probe which tables the configured Supabase project exposes.

Prints table names only; never a URL, key or row value.
"""

from app.database import get_db


TABLES = [
    "workspaces",
    "workspace_members",
    "memberships",
    "feedback_records",
    "import_runs",
    "import_run_files",
    "analysis_results",
    "themes",
    "theme_mentions",
    "recommendations",
    "trend_points",
    "datasets",
    "detected_issues",
]


def main() -> None:
    db = get_db()
    if db is None:
        print("no client: Supabase is not configured")
        return

    present, missing, other = [], [], []
    for table in TABLES:
        try:
            db.table(table).select("*").limit(1).execute()
            present.append(table)
        except Exception as exc:  # noqa: BLE001 - the error is the answer
            message = str(exc)
            if "PGRST205" in message or "Could not find the table" in message:
                missing.append(table)
            elif "permission denied" in message.lower() or "42501" in message:
                other.append(f"{table} (exists, permission denied)")
            else:
                other.append(f"{table} ({type(exc).__name__})")

    print("present:", ", ".join(present) or "-")
    print("missing:", ", ".join(missing) or "-")
    if other:
        print("unclear:", "; ".join(other))


if __name__ == "__main__":
    main()
