"""Fabricate a synthetic archive of past quotes in the ReQuote template.

Demo only. Deterministic (seeded) so the demo is reproducible.
Several parts recur across years at drifting prices to prove
"most recent quote wins". A handful of deliberately messy files are
appended at the end to exercise the indexer's fallback and skip-report
paths (see the README's "Handling messy real-world documents" section).
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

from docx import Document as DocxDocument

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from requote.branding import (format_filename_date, format_quote_date,
                              make_quote_number)
from requote.generator import generate_quote
from requote.models import LineItem, QuoteFields

IMG_DIR = ROOT / "assets" / "products"

# Fictional photonics catalog written for this demo; no text or pricing
# copied from any real vendor.
CATALOG = [
    {"part": "PR-AOM-1550-200", "img": "pr-aom.png", "base_price": 3200, "ship": "1 Week",
     "desc": "Fiber-coupled acousto-optic modulator for the 1550 nm band, 200 MHz center frequency, polarization-maintaining pigtails, sub-10 ns rise time."},
    {"part": "PR-RFD-200", "img": "pr-rfd.png", "base_price": 1600, "ship": "1 Week",
     "desc": "RF driver for 200 MHz AOMs with TTL and analog modulation inputs, combinable trigger modes, 24 V DC operation, SMA output."},
    {"part": "PR-EDFA-C-1W", "img": "pr-edfa1.png", "base_price": 5200, "ship": "3 Weeks",
     "desc": "Erbium-doped fiber amplifier, C-band, 1 W saturated output, greater than 30 dB small-signal gain, benchtop chassis."},
    {"part": "PR-EDFA-CY-5W", "img": "pr-edfa5.png", "base_price": 9500, "ship": "5 Weeks",
     "desc": "High-power erbium-ytterbium co-doped fiber amplifier, 5 W output, C-band, rack-mount chassis with front-panel display."},
    {"part": "PR-PM-3W", "img": "pr-pm.png", "base_price": 1150, "ship": "1 Week",
     "desc": "Thermopile optical power meter, 190 nm to 11 um sensor head, 3 W maximum average power, USB readout."},
    {"part": "PR-ES-10J", "img": "pr-es.png", "base_price": 1800, "ship": "2 Weeks",
     "desc": "Pyroelectric energy sensor, 100 uJ to 10 J range, broadband absorptive coating, BNC output, 10 kHz max repetition rate."},
    {"part": "PR-WM-1650", "img": "pr-wm.png", "base_price": 12500, "ship": "4 Weeks",
     "desc": "Fizeau-based wavelength meter, 1100 to 1700 nm, 0.2 pm accuracy, FC/APC fiber input, USB interface."},
    {"part": "PR-BP-CCD", "img": "pr-bp.png", "base_price": 4800, "ship": "2 Weeks",
     "desc": "CCD laser beam profiler, 190 to 1100 nm, real-time beam-width and M-squared analysis software included."},
    {"part": "PR-SPEC-NIR", "img": "pr-spec.png", "base_price": 8100, "ship": "3 Weeks",
     "desc": "Near-infrared spectrometer, 900 to 1700 nm InGaAs array, thermoelectrically cooled, USB interface with SDK."},
    {"part": "PR-LDD-10A", "img": "pr-ldd.png", "base_price": 1400, "ship": "2 Weeks",
     "desc": "Low-noise CW laser diode driver, 10 A output, constant-current and constant-power modes, analog modulation input."},
    {"part": "PR-TEC-5A", "img": "pr-tec.png", "base_price": 750, "ship": "1 Week",
     "desc": "Thermoelectric cooler controller, plus/minus 5 A, millikelvin-class stability, USB and analog setpoint control."},
    {"part": "PR-FSL-1030", "img": "pr-fsl.png", "base_price": 46000, "ship": "8 Weeks",
     "desc": "Femtosecond fiber laser, 1030 nm, sub-120 fs pulses, 80 MHz repetition rate, sealed maintenance-free architecture."},
]

FIRST = ["Alan", "Marisol", "Wei", "Priya", "Tomas", "Sofia", "James", "Nina", "Carlos", "Emma"]
LAST = ["Turner", "Lopez", "Chen", "Patel", "Novak", "Rossi", "Kim", "Weber", "Silva", "Baker"]
COMPANIES = ["Highland Photonics Group", "Cascade Research Labs", "Meridian Quantum Systems",
             "Fielding Applied Optics", "Bluewater Institute", "Lakeshore Research Inc",
             "Ashford Physics Dept", "Fibercore Systems", "Redstone National Lab", "Blue Ridge Optics"]


def price_at(base: int, d: date) -> str:
    """Prices drift up ~3%/yr from 2023 so newer quotes visibly differ."""
    years = (d - date(2023, 1, 1)).days / 365.25
    p = round(base * (1 + 0.03 * years), 0)
    return f"${p:,.2f}"


def main(n: int = 40) -> None:
    rng = random.Random(42)
    archive = ROOT / "archive"
    archive.mkdir(exist_ok=True)
    start = date(2023, 1, 9)
    for i in range(n):
        d = start + timedelta(days=int(i * (1290 / n)) + rng.randint(0, 9))
        picks = rng.sample(CATALOG, rng.choice([1, 1, 2, 2, 3]))
        items = [
            LineItem(c["part"], c["desc"], price_at(c["base_price"], d),
                     c["ship"], (IMG_DIR / c["img"]).read_bytes())
            for c in picks
        ]
        fields = QuoteFields(
            f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            rng.choice(COMPANIES),
            format_quote_date(d),
            make_quote_number(d, 1000 + i),
        )
        slug = picks[0]["desc"].split(",")[0].split(".")[0][:48].strip()
        out = archive / f"Quote -- {slug} -- {format_filename_date(d)}.docx"
        generate_quote(ROOT / "template" / "quote_template.docx", out, fields, items)
        print(f"  {out.name}")
    print(f"generated {n} quotes in {archive}")

    # --- deliberately messy files for the demo/README ---
    # 1) no date token in filename -> indexer falls back to in-document date
    generate_quote(ROOT / "template/quote_template.docx",
                   archive / "Quote -- legacy wavemeter order.docx",
                   QuoteFields("Casey Holt", "Old Archive Labs",
                               "March 3, 2025", "Q2503031042"),
                   [LineItem("PR-WM-1650", CATALOG[6]["desc"],
                             "$13,200.00", "4 Weeks",
                             (IMG_DIR / "pr-wm.png").read_bytes())])
    # 2) corrupted file -> skip report ("bad zip")
    (archive / "Quote -- water damaged -- 041524.docx").write_bytes(b"\x00corrupt" * 24)
    # 3) pre-2020 layout with a different table -> skip report ("no parts table")
    legacy = DocxDocument()
    t = legacy.add_table(rows=2, cols=3)
    for i, v in enumerate(["Item", "Details", "Cost"]):
        t.rows[0].cells[i].text = v
    for i, v in enumerate(["Widget", "Legacy line item", "$10.00"]):
        t.rows[1].cells[i].text = v
    legacy.save(str(archive / "Quote -- legacy format -- 060518.docx"))
    print("appended 3 deliberately-dirty archive files")


if __name__ == "__main__":
    main()
