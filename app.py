"""ReQuote — local quote automation demo for Photon Ridge Instruments."""
import re
from datetime import date
from pathlib import Path

import streamlit as st

from requote.branding import (ACCENT, COMPANY, DARK, PRIMARY, TOOL,
                              format_filename_date, format_quote_date,
                              make_quote_number)
from requote.generator import generate_quote
from requote.indexer import build_index, connect
from requote.models import LineItem, QuoteFields
from requote.search import find_latest, parse_parts

ROOT = Path(__file__).resolve().parent
DB = ROOT / "index.sqlite"
TEMPLATE = ROOT / "template" / "quote_template.docx"


@st.cache_resource
def db_conn(db_path: str):
    return connect(db_path)


@st.cache_data
def sidebar_stats(db_path: str, db_mtime: float) -> dict:
    """Aggregates for the sidebar, cached until the index file changes."""
    conn = db_conn(db_path)
    n_files = conn.execute("SELECT COUNT(*) c FROM files").fetchone()["c"]
    n_items = conn.execute("SELECT COUNT(*) c FROM items").fetchone()["c"]
    skipped = [(r["path"], r["reason"])
               for r in conn.execute("SELECT * FROM skipped")]
    parts = [(r["part_number"], r["n"], r["latest"]) for r in conn.execute(
        "SELECT part_number, COUNT(*) n, MAX(quote_date) latest "
        "FROM items GROUP BY part_key ORDER BY part_number")]
    return {"quotes": n_files - len(skipped), "items": n_items,
            "skipped": skipped, "parts": parts}

st.set_page_config(page_title=f"{TOOL} — {COMPANY}", page_icon="⛰️", layout="wide")

# Brand header: Photon Ridge palette from requote.branding; no web fonts
# (keeps the "runs 100% locally, zero network calls" claim honest)
st.markdown(f"""
<style>
html, body, [class*="st-"] {{ font-family: 'Segoe UI', sans-serif; }}
/* the font override above must not hit Material icon glyphs, which render
   their own font's ligatures (icon names would show as literal text) */
[data-testid="stIconMaterial"], span.material-symbols-rounded {{
    font-family: 'Material Symbols Rounded' !important; }}
h1, h2, h3 {{ color: {DARK}; }}
.rq-bar {{ background: {DARK}; padding: 10px 18px; border-radius: 6px;
           border-bottom: 4px solid {PRIMARY}; margin-bottom: 1rem; }}
.rq-bar span {{ color: #fff; font-weight: 800; font-size: 1.25rem;
                text-transform: uppercase; letter-spacing: .5px; }}
.rq-bar em {{ color: {ACCENT}; font-style: normal; font-weight: 600; }}
[data-testid="InputInstructions"] {{ display: none; }}  /* hide "Press Enter to apply" */
</style>""", unsafe_allow_html=True)

st.columns([1, 3])[0].image(str(ROOT / "assets" / "brand" / "logo.png"))
st.markdown('<div class="rq-bar"><span>REQUOTE</span> &nbsp; '
            '<em>archive search → most recent match → finished Word quote · '
            'runs 100% on this machine</em></div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Archive")
    archive_dir = st.text_input("Archive folder", str(ROOT / "archive"))
    if st.button("(Re)build index"):
        bar = st.progress(0.0, text="Indexing…")
        stats = build_index(Path(archive_dir), DB,
                            progress=lambda d, t, n: bar.progress(d / t, text=n))
        bar.empty()
        st.success(f"Indexed {stats['indexed']} new/changed quotes "
                   f"({stats['items']} line items). Skipped {stats['skipped']}.")
    if DB.exists():
        stats = sidebar_stats(str(DB), DB.stat().st_mtime)
        st.metric("Quotes indexed", stats["quotes"])
        st.metric("Line items", stats["items"])
        if stats["skipped"]:
            with st.expander(f"⚠️ {len(stats['skipped'])} file(s) need attention"):
                for path, reason in stats["skipped"]:
                    st.write(f"`{Path(path).name}` — {reason}")
        with st.expander("📦 Parts in archive"):
            for part, n, latest in stats["parts"]:
                st.write(f"`{part}` — {n} quote(s), latest {latest}")

st.subheader("1 · New quote details")
c1, c2, c3, c4 = st.columns(4)
customer = c1.text_input("Customer name", placeholder="Jane Doe")
company = c2.text_input("Company", placeholder="Acme Research Labs")
qdate = c3.date_input("Quote date", value=date.today())
qnumber = c4.text_input("Quote number", value=make_quote_number(date.today()))

st.subheader("2 · Part numbers")
raw = st.text_input("Enter part number(s) — comma or space separated",
                    placeholder="PR-AOM-1550-200, PR-RFD-200")

if raw and DB.exists():
    matches = find_latest(db_conn(str(DB)), parse_parts(raw))
    found = [m for m in matches if m.row is not None]
    st.subheader("3 · Matched from archive")
    for m in matches:
        if m.row is None:
            st.error(f"**{m.query}** — not found in any archived quote")
            continue
        r = m.row
        with st.container(border=True):
            ic, tc = st.columns([1, 4])
            if r["image"]:
                ic.image(r["image"])
            tc.markdown(
                f"**{r['part_number']}** — {r['price']} · ships {r['ship_date']}\n\n"
                f"{r['description']}\n\n"
                f":gray[Source: {r['quote_number']} · {r['quote_date']} · "
                f"{r['source_file']} · seen in {m.history_count} past quote(s)]")

    st.subheader("4 · Generate")
    if st.button("Generate Word quote", type="primary",
                 disabled=not (customer and company and found)):
        items = [LineItem(m.row["part_number"], m.row["description"],
                          m.row["price"], m.row["ship_date"], m.row["image"])
                 for m in found]
        fields = QuoteFields(customer, company,
                             format_quote_date(qdate), qnumber)
        safe_q = re.sub(r"[^A-Za-z0-9._-]+", "_", qnumber).strip("._-") or "quote"
        out = (ROOT / "output" /
               f"Quote -- {safe_q} -- {format_filename_date(qdate)}.docx")
        generate_quote(TEMPLATE, out, fields, items)
        st.success(f"Saved: `{out}`")
        st.download_button("Download quote (.docx)", out.read_bytes(),
                           file_name=out.name)
elif raw:
    st.info("Build the index first (sidebar).")
