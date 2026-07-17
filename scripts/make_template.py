"""Build the Photon Ridge quote template from scratch with python-docx.

The template carries sentinel placeholder values (branding.SENTINELS) that
generator.generate_quote replaces. Layout contract for the engine:
parts table header contains PART NUMBER; row 1 = prototype product row;
final row = SHIPPING.
"""
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from requote.branding import (COMPANY, DARK, PARTS_HEADER_TOKEN, REP,
                              SENTINELS, SHIPPING_LABEL, TAGLINE)

DARK_RGB = RGBColor(*(int(DARK.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)))


def _style(doc):
    n = doc.styles["Normal"]
    n.font.name = "Calibri"
    n.font.size = Pt(10)


def _heading(doc, text, size=11):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(size)
    r.font.color.rgb = DARK_RGB
    return p


def build(out: Path):
    doc = Document()
    _style(doc)

    logo = doc.add_paragraph()
    logo.add_run().add_picture(str(ROOT / "assets/brand/logo.png"), width=Inches(3.2))
    tag = doc.add_paragraph(TAGLINE)
    tag.runs[0].italic = True

    _heading(doc, "PRICE AND DELIVERY QUOTATION (valid for 30 days)", 13)

    meta = doc.add_table(rows=4, cols=2)
    meta.style = "Table Grid"
    rows = [
        ("Quote Number:", SENTINELS["quote_number"]),
        ("Quote Date:", SENTINELS["quote_date"]),
        ("Ship Date:", "Refer to quote table below"),
        ("Payment Options:", "Purchase order or credit card"),
    ]
    for i, (k, v) in enumerate(rows):
        meta.rows[i].cells[0].text = k
        meta.rows[i].cells[0].paragraphs[0].runs[0].bold = True
        meta.rows[i].cells[1].text = v

    doc.add_paragraph()
    tofrom = doc.add_table(rows=1, cols=2)
    to_cell, from_cell = tofrom.rows[0].cells
    to_cell.text = "To:"
    to_cell.paragraphs[0].runs[0].bold = True
    to_cell.add_paragraph(SENTINELS["customer_name"])
    to_cell.add_paragraph(SENTINELS["company_name"])
    from_cell.text = "From:"
    from_cell.paragraphs[0].runs[0].bold = True
    from_cell.add_paragraph(f"{REP['name']} — {REP['title']}")
    from_cell.add_paragraph(COMPANY)
    from_cell.add_paragraph(REP["phone"])
    from_cell.add_paragraph(REP["email"])

    doc.add_paragraph()
    parts = doc.add_table(rows=3, cols=5)
    parts.style = "Table Grid"
    headers = ["QTY", PARTS_HEADER_TOKEN, "DESCRIPTION", "UNIT PRICE $",
               "LEAD TIME (AFTER ORDER)"]
    for i, htxt in enumerate(headers):
        c = parts.rows[0].cells[i]
        c.text = htxt
        c.paragraphs[0].runs[0].bold = True
    proto = ["1", "SAMPLE-PART-1", "Sample product description", "$0.00", "TBD"]
    for i, v in enumerate(proto):
        parts.rows[1].cells[i].text = v
    ship = ["1", SHIPPING_LABEL,
            "All-inclusive shipping and freight to the customer's designated address",
            "$95.00", "-"]
    for i, v in enumerate(ship):
        parts.rows[2].cells[i].text = v
    # fixed layout so viewers (Word and LibreOffice alike) honor the widths;
    # autofit would equalize columns and clip the product images. LibreOffice
    # reads widths from tblGrid, so set those too — cell widths alone are
    # not enough.
    parts.autofit = False
    col_widths = [0.5, 1.3, 3.2, 1.0, 1.3]
    for width, col in zip(col_widths, parts.columns):
        for cell in col.cells:
            cell.width = Inches(width)
    for grid_col, width in zip(parts._tbl.tblGrid.findall(qn("w:gridCol")),
                               col_widths):
        grid_col.set(qn("w:w"), str(int(width * 1440)))

    doc.add_paragraph()
    _heading(doc, "WARRANTY")
    doc.add_paragraph(
        f"All items on this quotation include a one-year parts-and-labor "
        f"warranty honored by {COMPANY}.")

    _heading(doc, "ORDER PLACEMENT")
    doc.add_paragraph(
        f"Purchase orders: issue to {COMPANY}, "
        f"{', '.join(REP['address'])}, or email {REP['email']}. "
        f"Credit cards: call {REP['phone']}.")

    _heading(doc, "TERMS OF SALE")
    doc.add_paragraph(
        "A committed delivery date is provided at order acceptance. Quoted "
        "products are warranted free from defects in materials and "
        f"workmanship for one year from shipment. {COMPANY} may revise "
        "quotations any time prior to order acceptance.")

    doc.add_paragraph("Kind regards,")
    doc.add_paragraph(f"{REP['name']}\n{COMPANY}")

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    print(f"template -> {out}")


if __name__ == "__main__":
    build(ROOT / "template" / "quote_template.docx")
