"""Part-number lookup: most recent archived quote wins."""
import re
import sqlite3
from dataclasses import dataclass


@dataclass
class Match:
    query: str
    row: sqlite3.Row | None
    history_count: int


def parse_parts(raw: str) -> list[str]:
    parts, seen = [], set()
    for tok in re.split(r"[,\s]+", raw.strip()):
        if tok and tok.upper() not in seen:
            seen.add(tok.upper())
            parts.append(tok)
    return parts


def find_latest(conn: sqlite3.Connection, parts: list[str]) -> list[Match]:
    out = []
    for p in parts:
        key = p.strip().upper()
        row = conn.execute(
            "SELECT * FROM items WHERE part_key=? "
            "ORDER BY quote_date DESC, source_file DESC LIMIT 1", (key,)
        ).fetchone()
        n = conn.execute("SELECT COUNT(*) c FROM items WHERE part_key=?",
                         (key,)).fetchone()["c"]
        out.append(Match(p, row, n))
    return out
