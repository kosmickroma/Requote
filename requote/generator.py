"""Fill the quote template with new customer fields + line items."""
import copy
import io
from pathlib import Path

from docx import Document
from docx.shared import Inches
from docx.table import _Row

from .branding import COLUMNS, SENTINELS, SHIPPING_LABEL
from .docxio import W, find_parts_table
from .models import LineItem, QuoteFields


def _replace_everywhere(doc, mapping: dict[str, str]) -> None:
    """Replace sentinel strings in every paragraph, incl. inside textboxes.

    Handles run-splitting by collapsing a paragraph's direct-child run text
    into its first run when a sentinel spans runs. Only direct w:r/w:t
    children are touched so nested textbox paragraphs are never clobbered
    (they are visited as their own w:p elements).
    """
    for p in doc.element.iter(f"{W}p"):
        ts = [t for r in p.findall(f"{W}r") for t in r.findall(f"{W}t")]
        if not ts:
            continue
        full = "".join(t.text or "" for t in ts)
        new = full
        for old, repl in mapping.items():
            new = new.replace(old, repl)
        if new == full:
            continue
        ts[0].text = new
        for t in ts[1:]:
            t.text = ""


def _snapshot_rpr(cell):
    """Copy the first run's formatting in a cell (font/size/etc.)."""
    r = cell._tc.find(f".//{W}r")
    if r is None:
        return None
    rpr = r.find(f"{W}rPr")
    return copy.deepcopy(rpr) if rpr is not None else None


def _styled_run(paragraph, text, rpr):
    run = paragraph.add_run(text)
    if rpr is not None:
        run._r.insert(0, copy.deepcopy(rpr))
    return run


def _clear_cell(cell) -> None:
    cell.text = ""  # python-docx collapses the cell to one empty paragraph
    # strip any floating drawings/pictures that survive in the cell XML
    for tag in (f"{W}drawing", f"{W}pict"):
        for el in cell._tc.findall(f".//{tag}"):
            el.getparent().remove(el)


def _fill_desc_cell(cell, item: LineItem) -> None:
    rpr = _snapshot_rpr(cell)
    _clear_cell(cell)
    para = cell.paragraphs[0]
    if item.image_bytes:
        run = para.add_run()
        run.add_picture(io.BytesIO(item.image_bytes), width=Inches(1.5))
        para = cell.add_paragraph()
    _styled_run(para, item.description, rpr)


def _fill_text_cell(cell, text: str) -> None:
    rpr = _snapshot_rpr(cell)
    _clear_cell(cell)
    _styled_run(cell.paragraphs[0], text, rpr)


def _fill_row(row, item: LineItem) -> None:
    cells = row.cells
    _fill_text_cell(cells[COLUMNS["qty"]], "1")
    _fill_text_cell(cells[COLUMNS["part"]], item.part_number)
    _fill_desc_cell(cells[COLUMNS["desc"]], item)
    _fill_text_cell(cells[COLUMNS["price"]], item.price)
    _fill_text_cell(cells[COLUMNS["lead"]], item.ship_date)


def generate_quote(template_path: Path, out_path: Path,
                   fields: QuoteFields, items: list[LineItem]) -> Path:
    doc = Document(str(template_path))
    _replace_everywhere(doc, {
        SENTINELS["customer_name"]: fields.customer_name,
        SENTINELS["company_name"]: fields.company_name,
        SENTINELS["quote_number"]: fields.quote_number,
        SENTINELS["quote_date"]: fields.quote_date,
    })

    tbl = find_parts_table(doc)
    rows = list(tbl.rows)
    ship_idx = next(
        (i for i, r in enumerate(rows)
         if r.cells[COLUMNS["part"]].text.strip().upper().startswith(SHIPPING_LABEL)),
        None,
    )
    if ship_idx is None:
        raise ValueError(
            f"template parts table has no {SHIPPING_LABEL!r} row to anchor line items")
    prototype = copy.deepcopy(rows[1]._tr)
    ship_tr = rows[ship_idx]._tr
    for r in rows[1:ship_idx]:               # drop existing product rows
        r._tr.getparent().remove(r._tr)
    for item in items:                        # insert one row per item above SHIPPING
        tr = copy.deepcopy(prototype)
        ship_tr.addprevious(tr)
        _fill_row(_Row(tr, tbl), item)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path
