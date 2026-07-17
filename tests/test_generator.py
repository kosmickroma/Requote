from pathlib import Path

from docx import Document

from requote.generator import generate_quote
from requote.models import LineItem, QuoteFields

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "template" / "quote_template.docx"


def _all_text(doc):
    W_T = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"
    return " ".join(t.text or "" for t in doc.element.iter(W_T))


def test_generate_quote_two_items(tmp_path):
    img = sorted((ROOT / "assets" / "products").glob("*"))[0].read_bytes()
    fields = QuoteFields("Jane Doe", "Photon Corp", "July 16, 2026", "Q2607160001")
    items = [
        LineItem("TEST-AOM-1", "Test AOM description one", "$1,111.00", "3 to 5 Days", img),
        LineItem("TEST-RF-2", "Test RF driver description two", "$2,222.00", "1 Week", None),
    ]
    out = generate_quote(TEMPLATE, tmp_path / "out.docx", fields, items)
    doc = Document(str(out))
    text = _all_text(doc)
    assert "Jane Doe" in text and "Photon Corp" in text
    assert "Q2607160001" in text and "Q0000000000" not in text
    assert "Jordan Sample" not in text and "Sample Labs Inc" not in text
    assert "TEST-AOM-1" in text and "TEST-RF-2" in text
    assert "$1,111.00" in text and "SAMPLE-PART-1" not in text
    # at least the inserted product image is present as an inline shape
    assert len(doc.inline_shapes) >= 1
