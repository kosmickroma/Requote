from pathlib import Path

from docx import Document as DocxDocument

from requote.generator import generate_quote
from requote.indexer import build_index, connect
from requote.models import LineItem, QuoteFields

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "template" / "quote_template.docx"


def test_dirty_files_skip_cleanly_and_fallbacks_work(tmp_path):
    archive = tmp_path / "arch"
    archive.mkdir()
    f = QuoteFields("A B", "C Inc", "July 1, 2026", "Q2607011000")
    generate_quote(TEMPLATE, archive / "Quote -- ok -- 070126.docx", f,
                   [LineItem("PN-1", "clean item", "$10.00", "1 Week", None)])
    # no filename date -> in-document date fallback
    generate_quote(TEMPLATE, archive / "Quote -- undated file.docx",
                   QuoteFields("A B", "C Inc", "March 3, 2025", "Q2503031042"),
                   [LineItem("PN-2", "fallback item", "$20.00", "1 Week", None)])
    (archive / "Quote -- corrupt -- 010124.docx").write_bytes(b"\x00junk" * 10)
    legacy = DocxDocument()
    legacy.add_table(rows=1, cols=2).rows[0].cells[0].text = "Item"
    legacy.save(str(archive / "Quote -- legacy -- 020219.docx"))

    stats = build_index(archive, tmp_path / "ix.sqlite")
    assert stats["indexed"] == 2 and stats["skipped"] == 2

    conn = connect(tmp_path / "ix.sqlite")
    fb = conn.execute("SELECT quote_date FROM items WHERE part_key='PN-2'").fetchone()
    assert fb["quote_date"] == "2025-03-03"
    reasons = [r["reason"] for r in conn.execute("SELECT * FROM skipped")]
    assert len(reasons) == 2 and all(reasons)


def test_six_trailing_digits_that_are_not_a_date(tmp_path):
    # 'PO 445566' would parse as month 44 / day 55 — must fall back to the
    # in-document date instead of poisoning most-recent-wins ordering.
    archive = tmp_path / "arch"
    archive.mkdir()
    generate_quote(TEMPLATE, archive / "Quote for PO 445566.docx",
                   QuoteFields("A B", "C Inc", "May 5, 2024", "Q2405051042"),
                   [LineItem("PN-3", "po-named item", "$30.00", "1 Week", None)])
    build_index(archive, tmp_path / "ix.sqlite")
    conn = connect(tmp_path / "ix.sqlite")
    row = conn.execute("SELECT quote_date FROM items WHERE part_key='PN-3'").fetchone()
    assert row["quote_date"] == "2024-05-05"


def test_deleted_archive_files_are_purged_on_reindex(tmp_path):
    archive = tmp_path / "arch"
    archive.mkdir()
    f = QuoteFields("A B", "C Inc", "July 1, 2026", "Q2607011000")
    keep = archive / "Quote -- keep -- 070126.docx"
    drop = archive / "Quote -- drop -- 060126.docx"
    generate_quote(TEMPLATE, keep, f,
                   [LineItem("PN-K", "kept item", "$10.00", "1 Week", None)])
    generate_quote(TEMPLATE, drop, f,
                   [LineItem("PN-D", "dropped item", "$99.00", "1 Week", None)])
    db = tmp_path / "ix.sqlite"
    build_index(archive, db)

    drop.unlink()
    build_index(archive, db)
    conn = connect(db)
    assert conn.execute("SELECT COUNT(*) c FROM items WHERE part_key='PN-D'").fetchone()["c"] == 0
    assert conn.execute("SELECT COUNT(*) c FROM files").fetchone()["c"] == 1
    assert conn.execute("SELECT COUNT(*) c FROM items WHERE part_key='PN-K'").fetchone()["c"] == 1
