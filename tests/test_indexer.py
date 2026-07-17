from pathlib import Path

from requote.generator import generate_quote
from requote.indexer import build_index, connect
from requote.models import LineItem, QuoteFields

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "template" / "quote_template.docx"


def _make(archive, name, part, price, img=None):
    fields = QuoteFields("A B", "C Inc", "July 1, 2026", "Q2607011000")
    items = [LineItem(part, f"desc of {part}", price, "1 Week", img)]
    generate_quote(TEMPLATE, archive / name, fields, items)


def test_index_extracts_items_dates_images(tmp_path):
    archive = tmp_path / "arch"
    archive.mkdir()
    img = sorted((ROOT / "assets" / "products").glob("*"))[0].read_bytes()
    _make(archive, "Quote -- widget -- 070126.docx", "PN-1", "$100.00", img)
    _make(archive, "Quote -- widget -- 031524.docx", "PN-1", "$90.00")
    (archive / "not_a_quote.docx").write_bytes(b"garbage")

    db = tmp_path / "ix.sqlite"
    stats = build_index(archive, db)
    assert stats["indexed"] == 2 and stats["skipped"] == 1 and stats["items"] == 2

    conn = connect(db)
    rows = conn.execute(
        "SELECT * FROM items WHERE part_key='PN-1' ORDER BY quote_date DESC"
    ).fetchall()
    assert [r["quote_date"] for r in rows] == ["2026-07-01", "2024-03-15"]
    assert rows[0]["price"] == "$100.00"
    assert rows[0]["image"] and len(rows[0]["image"]) > 1000
    assert rows[0]["quote_number"] == "Q2607011000"

    # incremental: second run indexes nothing new
    stats2 = build_index(archive, db)
    assert stats2["indexed"] == 0
