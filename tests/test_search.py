from pathlib import Path

from requote.generator import generate_quote
from requote.indexer import build_index, connect
from requote.models import LineItem, QuoteFields
from requote.search import find_latest, parse_parts

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "template" / "quote_template.docx"


def test_parse_parts():
    # dedupe is case-insensitive, first spelling wins, order preserved
    assert parse_parts("PN-1, PN-2\n pn-1  PN-3") == ["PN-1", "PN-2", "PN-3"]


def test_most_recent_wins_and_missing_flagged(tmp_path):
    archive = tmp_path / "arch"
    archive.mkdir()
    f = QuoteFields("A B", "C Inc", "July 1, 2026", "Q2607011000")
    generate_quote(TEMPLATE, archive / "Quote -- a -- 070126.docx", f,
                   [LineItem("PN-9", "new desc", "$200.00", "1 Week", None)])
    generate_quote(TEMPLATE, archive / "Quote -- a -- 010224.docx", f,
                   [LineItem("pn-9", "old desc", "$150.00", "1 Week", None)])
    db = tmp_path / "ix.sqlite"
    build_index(archive, db)

    matches = find_latest(connect(db), ["PN-9", "NOPE-1"])
    assert matches[0].row["price"] == "$200.00"
    assert matches[0].history_count == 2          # case-insensitive across pn-9/PN-9
    assert matches[1].row is None and matches[1].query == "NOPE-1"
