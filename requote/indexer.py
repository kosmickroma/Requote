"""Scan an archive folder of Word quotes into a SQLite lookup index."""
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path

from docx import Document

from .branding import (COLUMNS, DOC_DATE_FMT, DOC_DATE_RE, FILENAME_DATE_RE,
                       PARTS_HEADER_TOKEN, QUOTE_NUMBER_RE, SHIPPING_LABEL)
from .docxio import doc_text, find_parts_table

A_BLIP = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
R_EMBED = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"

SCHEMA = """
CREATE TABLE IF NOT EXISTS items(
  part_number TEXT, part_key TEXT, description TEXT, price TEXT,
  ship_date TEXT, image BLOB, quote_number TEXT, quote_date TEXT,
  source_file TEXT);
CREATE INDEX IF NOT EXISTS ix_items_part ON items(part_key, quote_date);
CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, mtime REAL);
CREATE TABLE IF NOT EXISTS skipped(path TEXT, reason TEXT);
"""

NON_PARTS = {"", PARTS_HEADER_TOKEN}


def connect(db_path) -> sqlite3.Connection:
    # check_same_thread=False: Streamlit reruns execute on varying threads but
    # are serialized per session, so sharing one cached connection is safe.
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _quote_date(path: Path, text: str) -> str:
    m = re.search(FILENAME_DATE_RE, path.name)
    if m:
        mm, dd, yy = (int(g) for g in m.groups())
        try:
            return date(2000 + yy, mm, dd).isoformat()
        except ValueError:
            pass  # six trailing digits that aren't a real date (e.g. a PO number)
    m = re.search(f"({DOC_DATE_RE})", text)
    if m:
        return datetime.strptime(m.group(1), DOC_DATE_FMT).date().isoformat()
    raise ValueError("no quote date in filename or document")


def _quote_number(text: str) -> str:
    m = re.search(QUOTE_NUMBER_RE, text)
    return m.group(0) if m else ""


def _cell_image(cell, doc) -> bytes | None:
    for blip in cell._tc.iter(A_BLIP):
        rid = blip.get(R_EMBED)
        if rid and rid in doc.part.related_parts:
            return doc.part.related_parts[rid].blob
    return None


def _extract_items(path: Path):
    doc = Document(str(path))
    text = doc_text(doc)
    qdate = _quote_date(path, text)
    qnum = _quote_number(text)
    tbl = find_parts_table(doc)
    out = []
    for row in tbl.rows[1:]:
        cells = row.cells
        part = cells[COLUMNS["part"]].text.strip()
        key = part.upper()
        if key in NON_PARTS or key.startswith(SHIPPING_LABEL):
            continue
        out.append({
            "part_number": part,
            "part_key": key,
            "description": cells[COLUMNS["desc"]].text.strip(),
            "price": cells[COLUMNS["price"]].text.strip(),
            "ship_date": cells[COLUMNS["lead"]].text.strip(),
            "image": _cell_image(cells[COLUMNS["desc"]], doc),
            "quote_number": qnum,
            "quote_date": qdate,
            "source_file": path.name,
        })
    if not out:
        raise ValueError("no line items found")
    return out


def _purge_removed(conn, paths: list[Path]) -> None:
    """Drop rows for archive files that no longer exist on disk."""
    current = {str(p) for p in paths}
    names = {p.name for p in paths}
    for row in conn.execute("SELECT path FROM files").fetchall():
        if row["path"] not in current:
            conn.execute("DELETE FROM files WHERE path=?", (row["path"],))
    for row in conn.execute("SELECT DISTINCT path FROM skipped").fetchall():
        if row["path"] not in current:
            conn.execute("DELETE FROM skipped WHERE path=?", (row["path"],))
    for row in conn.execute("SELECT DISTINCT source_file f FROM items").fetchall():
        if row["f"] not in names:
            conn.execute("DELETE FROM items WHERE source_file=?", (row["f"],))


def build_index(archive_dir: Path, db_path: Path, progress=None) -> dict:
    conn = connect(db_path)
    stats = {"indexed": 0, "skipped": 0, "items": 0}
    # resolve() gives every file one canonical key regardless of how the
    # archive dir was spelled (relative vs absolute), keeping incremental
    # re-index and the purge below consistent across callers.
    paths = sorted(Path(archive_dir).resolve().glob("*.docx"))
    _purge_removed(conn, paths)
    for i, path in enumerate(paths):
        mtime = path.stat().st_mtime
        seen = conn.execute("SELECT mtime FROM files WHERE path=?",
                            (str(path),)).fetchone()
        if seen and seen["mtime"] == mtime:
            continue
        conn.execute("DELETE FROM items WHERE source_file=?", (path.name,))
        conn.execute("DELETE FROM skipped WHERE path=?", (str(path),))
        try:
            items = _extract_items(path)
        except Exception as exc:  # never abort the whole run on one bad file
            conn.execute("INSERT INTO skipped VALUES (?,?)", (str(path), str(exc)))
            stats["skipped"] += 1
            items = None
        else:
            for it in items:
                conn.execute(
                    "INSERT INTO items VALUES (:part_number,:part_key,:description,"
                    ":price,:ship_date,:image,:quote_number,:quote_date,:source_file)", it)
            stats["indexed"] += 1
            stats["items"] += len(items)
        conn.execute("INSERT OR REPLACE INTO files VALUES (?,?)", (str(path), mtime))
        if progress:
            progress(i + 1, len(paths), path.name)
    conn.commit()
    conn.close()
    return stats
