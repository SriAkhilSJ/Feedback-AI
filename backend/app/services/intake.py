"""Intake: CSV in, validated rows out (BR1.1–BR1.12, BR2.1–BR2.6).

Only ``.csv`` files are read. A file is unreadable when its bytes cannot be
decoded or it carries no feedback text column; either way the file is named and
the run continues. A row with no usable text is skipped and counted separately
from a duplicate.

Nothing here talks to the model or the database: parsing yields rows, and
:func:`dedupe_key` yields the content-derived key the run writes.
"""

import csv
import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
import io
import pathlib
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.config import settings as default_settings

TEXT_ALIASES = (
    "text",
    "feedback",
    "feedback text",
    "comment",
    "comments",
    "review",
    "reviews",
    "message",
    "description",
    "content",
    "response",
    "verbatim",
    "notes",
    "customer feedback",
)

DATE_ALIASES = (
    "date",
    "submitted at",
    "submitted",
    "created at",
    "created",
    "timestamp",
    "date submitted",
    "review date",
    "feedback date",
)

RATING_ALIASES = (
    "rating",
    "score",
    "stars",
    "satisfaction",
    "nps",
    "rating 1 5",
    "rating out of 5",
)

NAME_ALIASES = (
    "name",
    "customer",
    "customer name",
    "full name",
    "reviewer",
    "reviewer name",
    "user",
    "person",
)

DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d-%m-%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%b %d, %Y",
    "%B %d, %Y",
    "%d %b %Y",
    "%d %B %Y",
)

WHITESPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class ColumnMap:
    """Which CSV column carries which field."""

    text: str
    date: Optional[str] = None
    rating: Optional[str] = None
    name: Optional[str] = None


@dataclass(frozen=True)
class ParsedRow:
    """One validated feedback row."""

    text: str
    submitted_at: Optional[datetime]
    rating: Optional[int]
    customer_name: Optional[str]
    source_row: int
    date_was_missing: bool


@dataclass
class ParsedFile:
    """The result of parsing one uploaded file."""

    name: str
    readable: bool
    rows: List[ParsedRow] = field(default_factory=list)
    skipped: int = 0
    reason: Optional[str] = None
    columns: Optional[ColumnMap] = None


def is_csv(filename: str) -> bool:
    """True when the file name ends with ``.csv`` (BR1.1)."""
    return bool(filename) and filename.strip().lower().endswith(".csv")


def _normalise_header(header: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", " ", (header or "").strip().lower())
    return WHITESPACE.sub(" ", cleaned).strip()


def _match(headers: List[str], aliases: tuple, exact_only: bool = False) -> Optional[str]:
    normalised = {_normalise_header(header): header for header in headers}
    for alias in aliases:
        if alias in normalised:
            return normalised[alias]
    if exact_only:
        return None
    for alias in aliases:
        for key, original in normalised.items():
            if key.startswith(alias + " ") or key.endswith(" " + alias):
                return original
    return None


def detect_columns(headers: List[str]) -> Optional[ColumnMap]:
    """Resolve the feedback text column and the optional columns (BR1.2, BR1.3).

    Returns ``None`` when no header can serve as the feedback text, which makes
    the file unreadable rather than silently empty.
    """
    if not headers:
        return None
    text_column = _match(headers, TEXT_ALIASES)
    if text_column is None:
        return None
    remaining = [header for header in headers if header != text_column]
    return ColumnMap(
        text=text_column,
        date=_match(remaining, DATE_ALIASES),
        rating=_match(remaining, RATING_ALIASES),
        name=_match(remaining, NAME_ALIASES, exact_only=True),
    )


def normalise_text(text: str) -> str:
    """Collapse whitespace and case-fold, for comparison only."""
    return WHITESPACE.sub(" ", (text or "").strip()).casefold()


def parse_rating(value: Any) -> Optional[int]:
    """Read a 1–5 rating; anything else is absent rather than fatal (BR1.3)."""
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    try:
        number = int(float(raw))
    except (TypeError, ValueError):
        return None
    if 1 <= number <= 5:
        return number
    return None


def parse_date(value: Any) -> Optional[datetime]:
    """Read a submission date; an unparsable value is absent, not fatal (BR1.3)."""
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    candidate = raw.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        parsed = None
    if parsed is None:
        for pattern in DATE_FORMATS:
            try:
                parsed = datetime.strptime(raw, pattern)
                break
            except ValueError:
                continue
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _decode(content: bytes) -> Optional[str]:
    # latin-1 is deliberately not a fallback: it decodes every byte sequence,
    # so a binary file would be parsed as mojibake instead of being reported
    # unreadable. Two real text encodings are tried, then the file is refused.
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return None


def parse_csv(
    name: str,
    content: bytes,
    max_text_chars: Optional[int] = None,
) -> ParsedFile:
    """Parse one CSV file into validated rows, or explain why it cannot be read."""
    limit = max_text_chars or default_settings.MAX_FEEDBACK_TEXT_CHARS
    decoded = _decode(content)
    if decoded is None:
        return ParsedFile(name=name, readable=False, reason="the file is not text this system can decode")

    stream = io.StringIO(decoded, newline="")
    try:
        reader = csv.DictReader(stream)
        headers = [header for header in (reader.fieldnames or []) if header]
        if not headers:
            return ParsedFile(name=name, readable=False, reason="the file has no header row")

        columns = detect_columns(headers)
        if columns is None:
            return ParsedFile(
                name=name,
                readable=False,
                reason="no column could be read as the feedback text",
            )

        rows: List[ParsedRow] = []
        skipped = 0
        for offset, raw_row in enumerate(reader, start=2):
            text = (raw_row.get(columns.text) or "").strip()
            normalised = normalise_text(text)
            if len(normalised) < 2 or not any(character.isalnum() for character in normalised):
                skipped += 1
                continue

            submitted_at = parse_date(raw_row.get(columns.date)) if columns.date else None
            rows.append(
                ParsedRow(
                    text=text[:limit],
                    submitted_at=submitted_at,
                    rating=parse_rating(raw_row.get(columns.rating)) if columns.rating else None,
                    customer_name=(
                        (raw_row.get(columns.name) or "").strip() or None
                    )
                    if columns.name
                    else None,
                    source_row=offset,
                    date_was_missing=submitted_at is None,
                )
            )
    except csv.Error as exc:
        return ParsedFile(name=name, readable=False, reason=f"the CSV structure is invalid ({exc})")

    return ParsedFile(
        name=name,
        readable=True,
        rows=rows,
        skipped=skipped,
        columns=columns,
    )


def dedupe_key(
    workspace_id: str,
    text: str,
    submitted_at: Optional[datetime],
    source_file: Optional[str],
    source_row: Optional[int],
    date_was_missing: bool,
) -> str:
    """Derive the duplicate key from content and position (BR2.1, BR2.2, BR2.4).

    A dated record is identified by workspace, normalised text and date. A
    date-less record is identified by workspace, normalised text, file and row,
    so identical text in another row or another file is still imported. The key
    is an md5 of those parts: it survives a restart, unlike ``hash()``.
    """
    normalised = normalise_text(text)
    if not date_was_missing and submitted_at is not None:
        basis = f"{workspace_id}|{normalised}|{submitted_at.isoformat()}"
    else:
        basis = f"{workspace_id}|{normalised}|{source_file or ''}|{source_row or 0}"
    return hashlib.md5(basis.encode("utf-8")).hexdigest()


def feedback_id_for(dedupe_key_value: str) -> str:
    """A readable record id derived from the dedupe key, stable across restarts."""
    return f"fb-{dedupe_key_value[:16]}"


def outcome_for(rows_imported: int, rows_skipped: int) -> str:
    """``ok`` when every usable row landed, ``partial`` when some were skipped."""
    return "ok" if rows_skipped == 0 else "partial"


ZIP_SUFFIX = ".zip"


def is_zip(name: str) -> bool:
    """A .zip is the only archive accepted: it is what a phone can hand over."""
    return name.lower().endswith(ZIP_SUFFIX)


def expand_archives(
    files: Sequence[Tuple[str, bytes]],
    max_member_bytes: int,
    max_total_bytes: int,
) -> Tuple[List[Tuple[str, bytes]], Optional[str]]:
    """Unpack .zip uploads into their .csv members.

    A phone browser cannot open a folder picker, so the easiest thing to move to a
    phone is one zip. Only .csv members are taken, paths must stay inside the
    archive, encrypted members are refused, and every declared size is checked
    before the bytes are read: an archive that expands past the run's ceiling is a
    refusal, not a memory exhaustion.

    The size ceiling is applied to what the archive expands to, not to plain CSV
    uploads: ``runs.start_run`` already refuses those with a message a person can
    act on, and it names the limit it applied.

    Returns the expanded list and, when the archive cannot be used, one sentence
    naming what is wrong.
    """
    expanded: List[Tuple[str, bytes]] = []
    unpacked_bytes = 0

    for name, content in files:
        if not is_zip(name):
            expanded.append((name, content))
            continue

        try:
            archive = zipfile.ZipFile(io.BytesIO(content))
        except zipfile.BadZipFile:
            return [], f"{name} is not a readable zip file. Re-zip the CSVs and try again."

        with archive:
            members = [member for member in archive.infolist() if not member.is_dir()]
            if not members:
                return [], f"{name} is empty."

            csv_members = [member for member in members if member.filename.lower().endswith(".csv")]
            if not csv_members:
                return [], f"{name} contains no .csv file, so there is nothing to analyse."

            for member in csv_members:
                if member.flag_bits & 0x1:
                    return [], f"{name} contains an encrypted file; remove the password and try again."

                member_path = pathlib.PurePosixPath(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    return [], f"{name} contains an unsafe path, so it was not opened."

                if member.file_size > max_member_bytes:
                    return [], f"{name}/{member.filename} is larger than one file may be."

                unpacked_bytes += member.file_size
                if unpacked_bytes > max_total_bytes:
                    return [], f"{name} expands beyond the size one run may read."

                data = archive.read(member)
                if len(data) > max_member_bytes:
                    return [], f"{name}/{member.filename} is larger than one file may be."

                expanded.append((f"{name}/{member.filename}", data))

    return expanded, None


def describe_folder(files: Sequence[Tuple[str, bytes]]) -> Dict[str, Any]:
    """Tell the three unusable-folder states apart from a ready one (BR1.6).

    ``state`` is ``empty`` (nothing was selected), ``no_csv`` (files were
    selected but none is a CSV), ``no_readable_csv`` (CSVs were selected but not
    one of them parses into a feedback text column) or ``ready``. A file is
    read here, not just named: an extension says nothing about whether the file
    can be decoded or carries a text column, and a folder of corrupt exports
    must not start a run that has nothing to do.
    """
    if not files:
        return {"state": "empty", "message": "Choose a folder that contains CSV files."}

    csv_files = [(name, content) for name, content in files if is_csv(name)]
    if not csv_files:
        return {
            "state": "no_csv",
            "message": "That folder has files but no .csv file, so there is nothing to analyse.",
        }

    readable = []
    unusable = []
    for name, content in csv_files:
        parsed = parse_csv(name, content)
        if parsed.readable:
            readable.append(name)
        else:
            unusable.append(name)

    if not readable:
        return {
            "state": "no_readable_csv",
            "message": (
                "That folder has .csv files, but none of them can be read: every file is either "
                "corrupt or has no column that could be the feedback text "
                f"({', '.join(sorted(unusable))})."
            ),
        }

    ignored = len(files) - len(csv_files)
    return {
        "state": "ready",
        "message": f"{len(readable)} CSV file(s) ready."
        + (f" {len(unusable)} .csv file(s) cannot be read and will be reported." if unusable else "")
        + (f" {ignored} other file(s) will be ignored." if ignored else ""),
        "files": readable,
        "unreadable": sorted(unusable),
    }
