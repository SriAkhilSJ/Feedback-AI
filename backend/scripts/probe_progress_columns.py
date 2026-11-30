"""Prove the progress columns are writable through the app's own client.

Reads the newest run, writes back the values it already has (so nothing changes),
and reads them again. A column name the schema does not have fails here rather
than on a person's next run. Prints counts only; never an id or a key.
"""

from app.database import get_db


def main() -> None:
    db = get_db()
    if db is None:
        print("no client: Supabase is not configured")
        return

    rows = db.table("import_runs").select("*").order("started_at", desc=True).limit(1).execute().data
    if not rows:
        print("no runs exist yet")
        return

    run = rows[0]
    current = {
        "files_total": int(run.get("files_total") or 0),
        "rows_total": int(run.get("rows_total") or 0),
        "rows_analysed": int(run.get("rows_analysed") or 0),
    }
    print("newest run state:", run.get("state"))
    print("current counters:", current)

    db.table("import_runs").update(current).eq("id", run["id"]).execute()

    again = db.table("import_runs").select("files_total,rows_total,rows_analysed").eq(
        "id", run["id"]
    ).limit(1).execute().data[0]
    print("after rewrite:", again)
    print("columns accepted:", all(key in again for key in current))


if __name__ == "__main__":
    main()
