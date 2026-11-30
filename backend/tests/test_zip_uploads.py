import io
import pathlib
import zipfile


def make_zip(entries):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries:
            archive.writestr(name, content)
    return buffer.getvalue()


def test_zip_is_unpacked_into_its_csv_members():
    from app.services import intake

    csv_a = "date,customer,rating,feedback\n2026-09-01,Ada,5,Fast delivery\n"
    csv_b = "date,customer,rating,feedback\n2026-09-02,Ben,2,Checkout crashed\n"
    payload = make_zip([("september.csv", csv_a), ("notes.txt", "ignore me"), ("october.csv", csv_b)])

    expanded, error = intake.expand_archives(
        [("sample.zip", payload)],
        max_member_bytes=1024 * 1024,
        max_total_bytes=4 * 1024 * 1024,
    )

    assert error is None
    assert [name for name, _ in expanded] == ["sample.zip/september.csv", "sample.zip/october.csv"]
    folder = intake.describe_folder(expanded)
    assert folder["state"] == "ready"


def test_a_zip_without_a_csv_is_refused_with_a_sentence():
    from app.services import intake

    payload = make_zip([("readme.txt", "nothing here")])
    expanded, error = intake.expand_archives(
        [("sample.zip", payload)], max_member_bytes=1024 * 1024, max_total_bytes=4 * 1024 * 1024
    )

    assert expanded == []
    assert "no .csv" in error


def test_a_zip_that_tries_to_escape_its_folder_is_refused():
    from app.services import intake

    payload = make_zip([("../../etc/passwd.csv", "text\nhello")])
    expanded, error = intake.expand_archives(
        [("sample.zip", payload)], max_member_bytes=1024 * 1024, max_total_bytes=4 * 1024 * 1024
    )

    assert expanded == []
    assert "unsafe path" in error


def test_a_file_that_is_not_a_zip_says_so_instead_of_crashing():
    from app.services import intake

    expanded, error = intake.expand_archives(
        [("sample.zip", b"this is not a zip")],
        max_member_bytes=1024 * 1024,
        max_total_bytes=4 * 1024 * 1024,
    )

    assert expanded == []
    assert "not a readable zip" in error


def test_a_zip_that_expands_past_the_ceiling_is_refused_before_reading():
    from app.services import intake

    payload = make_zip([("big.csv", "text\n" + ("x" * 5000))])
    expanded, error = intake.expand_archives(
        [("sample.zip", payload)], max_member_bytes=1024, max_total_bytes=2048
    )

    assert expanded == []
    assert "larger than one file may be" in error


def test_a_plain_csv_passes_through_untouched():
    from app.services import intake

    content = b"feedback\nhello\n"
    expanded, error = intake.expand_archives(
        [("plain.csv", content)], max_member_bytes=1024 * 1024, max_total_bytes=4 * 1024 * 1024
    )

    assert error is None
    assert expanded == [("plain.csv", content)]
