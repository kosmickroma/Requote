"""Shared low-level Word-XML helpers used by the generator and the indexer."""
from .branding import PARTS_HEADER_TOKEN

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def doc_text(doc) -> str:
    """All visible text in the document, joined — one tree walk."""
    return " ".join(t.text or "" for t in doc.element.iter(f"{W}t"))


def find_parts_table(doc):
    for tbl in doc.tables:
        header = " ".join(c.text.upper() for c in tbl.rows[0].cells)
        if PARTS_HEADER_TOKEN in header:
            return tbl
    raise ValueError(f"no parts table (header containing {PARTS_HEADER_TOKEN!r}) found")
