"""Single source of truth for the demo brand and template placeholders.

Point these at any template's placeholder values and conventions and the
engine works unchanged — this module is the only place brand and template
knowledge lives.
"""
from datetime import date

COMPANY = "Photon Ridge Instruments"
TAGLINE = "Precision photonics for research labs"
TOOL = "ReQuote"

PRIMARY = "#0e7490"   # deep cyan
DARK = "#164e63"
ACCENT = "#f59e0b"    # amber

REP = {
    "name": "Alex Rivera",
    "title": "Applications Engineering",
    "email": "sales@photonridge.example",
    "phone": "(555) 014-7788",
    "address": ["42 Summit Way, Suite 200", "Boulder, CO 80301"],
}

# Placeholder values baked into template/quote_template.docx; the generator
# replaces every occurrence at generation time.
SENTINELS = {
    "customer_name": "Jordan Sample",
    "company_name": "Sample Labs Inc",
    "quote_number": "Q0000000000",
    "quote_date": "January 1, 2026",
}

# Wordmark pieces derived from COMPANY for the generated logo/product art.
_words = COMPANY.upper().split()
WORDMARK_MAIN = " ".join(_words[:-1]) if len(_words) > 1 else COMPANY.upper()
WORDMARK_SUB = _words[-1] if len(_words) > 1 else ""

# ---- Template layout & convention contract --------------------------------
# The generator, indexer, and template builder all read these; retargeting a
# different company template means editing this module only.
PARTS_HEADER_TOKEN = "PART NUMBER"   # substring identifying the parts table header row
SHIPPING_LABEL = "SHIPPING"          # PART NUMBER cell text marking the shipping row
COLUMNS = {"qty": 0, "part": 1, "desc": 2, "price": 3, "lead": 4}

QUOTE_NUMBER_RE = r"\bQ\d{8,12}\b"           # how quote numbers appear in documents
DOC_DATE_RE = r"[A-Z][a-z]+ \d{1,2}, \d{4}"  # in-document date, e.g. "March 3, 2025"
DOC_DATE_FMT = "%B %d, %Y"
FILENAME_DATE_RE = r"(\d{2})(\d{2})(\d{2})\s*\.docx$"  # MMDDYY before the extension


def make_quote_number(d: date, seq: int = 1000) -> str:
    return f"Q{d:%y%m%d}{seq}"


def format_quote_date(d: date) -> str:
    """Human-readable date matching DOC_DATE_FMT (no platform-specific %-d)."""
    return f"{d:%B} {d.day}, {d:%Y}"


def format_filename_date(d: date) -> str:
    return f"{d:%m%d%y}"
