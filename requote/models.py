from dataclasses import dataclass


@dataclass
class QuoteFields:
    customer_name: str
    company_name: str
    quote_date: str      # e.g. "July 16, 2026"
    quote_number: str    # e.g. "Q2601010001"


@dataclass
class LineItem:
    part_number: str
    description: str
    price: str           # preformatted, e.g. "$3,395.00"
    ship_date: str       # e.g. "3 to 5 Days"
    image_bytes: bytes | None = None
