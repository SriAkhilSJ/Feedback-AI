"""Intake: columns, rows, unreadable files and the duplicate key (BR1, BR2)."""

from datetime import datetime, timezone

from app.services import intake
from app.services.intake import (
    dedupe_key,
    describe_folder,
    detect_columns,
    is_csv,
    parse_csv,
    parse_date,
    parse_rating,
)


def test_only_csv_files_are_read():
    assert is_csv("November_Feedback.CSV") is True
    assert is_csv("November_Feedback.xlsx") is False
    assert is_csv("") is False


def test_columns_are_detected_with_aliases():
    columns = detect_columns(["Customer Comment", "Submitted At", "Stars", "Customer Name"])

    assert columns is not None
    assert columns.text == "Customer Comment"
    assert columns.date == "Submitted At"
    assert columns.rating == "Stars"
    assert columns.name == "Customer Name"


def test_optional_columns_are_absent_without_failing():
    columns = detect_columns(["feedback"])

    assert columns is not None
    assert columns.date is None
    assert columns.rating is None
    assert columns.name is None


def test_a_file_without_a_text_column_is_unreadable():
    parsed = parse_csv("no-text-column.csv", b"id,score\n1,5\n")

    assert parsed.readable is False
    assert "feedback text" in (parsed.reason or "")


def test_a_binary_file_is_named_unreadable():
    parsed = parse_csv("corrupt.csv", b"\xff\xfe\x00\x81binary")

    assert parsed.readable is False
    assert parsed.reason is not None


def test_a_file_without_a_header_row_is_unreadable():
    parsed = parse_csv("empty.csv", b"")

    assert parsed.readable is False


def test_malformed_rows_are_skipped_and_counted():
    content = b'text,date\n"Good phone call",2024-11-01\n"",2024-11-02\n"   ",2024-11-03\n'

    parsed = parse_csv("mixed.csv", content)

    assert parsed.readable is True
    assert len(parsed.rows) == 1
    assert parsed.skipped == 2
    assert intake.outcome_for(len(parsed.rows), parsed.skipped) == "partial"


def test_rows_without_a_date_are_marked_and_ordered():
    content = b'Feedback\n"Checkout was quick"\n"Checkout was quick"\n'

    parsed = parse_csv("dateless.csv", content)

    assert len(parsed.rows) == 2
    assert all(row.date_was_missing for row in parsed.rows)
    assert [row.source_row for row in parsed.rows] == [2, 3]


def test_rating_and_date_parsers_tolerate_junk():
    assert parse_rating("4") == 4
    assert parse_rating("4.0") == 4
    assert parse_rating("9") is None
    assert parse_rating("great") is None
    assert parse_date("2024-11-01") == datetime(2024, 11, 1, tzinfo=timezone.utc)
    assert parse_date("01/11/2024") == datetime(2024, 11, 1, tzinfo=timezone.utc)
    assert parse_date("not a date") is None
    assert parse_date("") is None


def test_dated_duplicate_key_ignores_file_and_row():
    first = dedupe_key("ws-a", "Same  text", datetime(2024, 11, 1, tzinfo=timezone.utc), "a.csv", 2, False)
    second = dedupe_key("ws-a", "same text", datetime(2024, 11, 1, tzinfo=timezone.utc), "b.csv", 9, False)

    assert first == second


def test_dateless_duplicate_key_separates_file_and_row():
    stamp = None
    first = dedupe_key("ws-a", "same text", stamp, "a.csv", 2, True)
    second = dedupe_key("ws-a", "same text", stamp, "a.csv", 3, True)
    third = dedupe_key("ws-a", "same text", stamp, "b.csv", 2, True)

    assert len({first, second, third}) == 3


def test_records_in_two_workspaces_never_share_a_key():
    stamp = datetime(2024, 11, 1, tzinfo=timezone.utc)

    assert dedupe_key("ws-a", "text", stamp, "a.csv", 2, False) != dedupe_key(
        "ws-b", "text", stamp, "a.csv", 2, False
    )


def test_folder_states_are_distinguished():
    assert describe_folder([])["state"] == "empty"
    assert describe_folder([("notes.txt", b"hello"), ("sheet.xlsx", b"x")])["state"] == "no_csv"
    assert describe_folder([("notes.txt", b"hello"), ("feedback.csv", b"text\n\"good\"\n")])["state"] == "ready"


def test_a_folder_of_corrupt_csvs_is_not_ready():
    """BR1.6: files with the right extension but no usable content are their own state."""
    folder = [
        ("corrupt-one.csv", b"\xff\xfe\x00\x81binary\x00data"),
        ("corrupt-two.csv", b"\xff\xfe\x00\x81"),
    ]

    described = describe_folder(folder)

    assert described["state"] == "no_readable_csv"
    assert described["message"] != describe_folder([])["message"]
    assert described["message"] != describe_folder([("notes.txt", b"hello")])["message"]


def test_a_folder_of_columnless_csvs_is_not_ready():
    """BR1.6: a CSV whose header carries no feedback text column cannot start a run."""
    folder = [("export.csv", b"id,score\n1,5\n"), ("other.csv", b'a,b\n"x","y"\n')]

    described = describe_folder(folder)

    assert described["state"] == "no_readable_csv"
    assert "no column that could be the feedback text" in described["message"]


def test_one_readable_csv_makes_the_folder_ready_and_names_the_rest():
    folder = [
        ("good.csv", b"text\n\"the coffee was good\"\n"),
        ("corrupt.csv", b"\xff\xfe\x00\x81binary"),
        ("notes.txt", b"hello"),
    ]

    described = describe_folder(folder)

    assert described["state"] == "ready"
    assert described["files"] == ["good.csv"]
    assert described["unreadable"] == ["corrupt.csv"]
    assert "ignored" in described["message"]


def test_long_text_is_truncated_to_the_configured_ceiling():
    content = ('text\n"' + ("x" * 50) + '"\n').encode("utf-8")

    parsed = parse_csv("long.csv", content, max_text_chars=10)

    assert len(parsed.rows[0].text) == 10
