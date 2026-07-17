# ReQuote

Local document automation: search 2,500 past Word quotes by part number, generate a finished branded quote in seconds.

![ReQuote hero screenshot](docs/img/hero.png)

**▶ [Watch the 44-second demo](https://youtu.be/k8whToDGExs)**

![ReQuote demo](docs/img/demo.gif)

## The problem

Sales and applications engineering teams at instrument and equipment companies rebuild quotes by hand, over and over. A rep needs a price for a part: they dig through a shared drive for the last quote that included it, copy the description and product photo into a new document, guess whether the price is still current, and restyle whatever broke in the copy-paste. Ten to thirty minutes per quote, done dozens of times a week, and every manual copy is a chance to paste in last year's price or the wrong customer's name.

ReQuote turns that into: type a part number, get the most recent price with full provenance, click generate.

## What it does

- **Indexes an archive of Word quotes** into a local SQLite database — no cloud upload, no API calls.
- **Searches by part number**, case-insensitively, and always returns the most recently quoted price for that part.
- **Generates a new quote** in the company's own Word template, with the matched description, price, and product photo already filled in.
- **Shows its work** — every match traces back to the exact source quote, quote date, and how many times that part has appeared in the archive.

![Match cards and generated quote](docs/img/generate.png)

100% local: your pricing and customer data never leave the machine.

## Quickstart

```bash
make setup && make demo && make run
```

Or, without `make`:

```bash
python3 -m venv .venv && .venv/bin/pip install python-docx streamlit pillow pytest
.venv/bin/python scripts/make_assets.py && .venv/bin/python scripts/make_template.py && .venv/bin/python scripts/make_archive.py
.venv/bin/python -c "from requote.indexer import build_index; print(build_index('archive','index.sqlite'))"
.venv/bin/streamlit run app.py
```

`make demo` builds everything from scratch: the brand logo and product photos, the Word template, ~40 synthetic quotes spanning 2023–2026, and the search index. Nothing in this repo is a static fixture — clone it and it generates its own demo data.

## Architecture

```mermaid
flowchart LR
    A[archive/*.docx] --> B[indexer.py]
    B --> C[(SQLite index)]
    C <--> D[Streamlit app.py]
    D --> E[generator.py]
    E --> F[output/*.docx]
```

The engine (`indexer.py`, `search.py`, `generator.py`) knows nothing about Streamlit, and `app.py` is a thin UI layer over it — either half can be swapped independently. Brand and template knowledge (company name, palette, rep info, and the exact placeholder strings baked into the `.docx` template) live in one place, `requote/branding.py`. Point that module at a different template's placeholder values and the engine works unchanged: swap the config, keep the engine.

## Handling messy real-world documents

This is the part of the project that isn't a CRUD app: the inputs are Word documents assembled over years by different people, and the tool has to survive that.

**Word splits your text mid-sentence.** A `.docx` paragraph isn't one string — Word breaks it into multiple "runs" whenever formatting changes mid-sentence (a spell-check pass, a copy-paste, a font tweak), and a sentinel placeholder like `Jordan Sample` can end up split across two or three runs that each look unremarkable on their own. Naive find-and-replace on each run misses it. ReQuote's generator collapses each paragraph's runs into a single logical string, does the replacement there, and writes the result back into the first run — including runs that live inside floating textboxes, which Word stores as their own nested paragraphs and which a text-only search would skip entirely.

**Dates lie.** The archive's filenames mostly encode a date (`Quote -- <slug> -- 070126.docx`), but not always — files get renamed, re-saved, or dragged in from an old backup with a description-only name. The indexer tries the filename first, falls back to parsing a date out of the document body, and only gives up and skips the file if neither works. The demo archive includes `Quote -- legacy wavemeter order.docx`, which has no date in its filename and is indexed correctly anyway via that fallback.

**Never fail silently.** A skip report with a reason for every excluded file. Silently dropping a bad file from the index means a rep searches for a part and gets no result with no explanation — worse than a crash, because nothing tells you to go check. The demo archive includes two files built to fail: a truncated/corrupted `.docx` (unreadable as a zip) and a pre-2020 "legacy layout" quote whose parts table doesn't have the header the engine expects. Both land in the skip report with the actual exception message, and the run finishes cleanly instead of aborting.

![Skip report](docs/img/skip-report.png)

**Trust needs provenance.** Every price ReQuote surfaces is traceable to the exact quote file and date it came from, plus how many times that part number has appeared across the whole archive — so a rep can sanity-check a price jump instead of taking it on faith.

**Incremental by default.** Re-indexing an archive of thousands of files on every app launch doesn't scale. The indexer tracks each file's modification time and only re-parses files that are new or changed since the last run.

## Config-driven templating

The generator never hardcodes a company name, address, or placeholder string — it reads them from `requote/branding.py` and replaces exactly those strings wherever they appear in the template, including inside the parts table and textboxes. The template itself (`template/quote_template.docx`) is built by `scripts/make_template.py` with `python-docx`, so the whole demo — logo, product photos, template, archive, index — regenerates from source with one command.

## Benchmarks

Measured by [`scripts/bench.py`](scripts/bench.py), which generates a 2,500-quote synthetic archive (1–3 line items each, product images embedded) and times every stage. Reproduce with `make bench` — numbers below are from one run on a desktop Linux machine; your hardware will vary.

| Stage | Measured |
|---|---|
| One-time index of 2,500 quotes (4,501 line items) | ~61 s |
| Re-index when nothing changed | 0.14 s |
| Part-number search, median / p95 of 600 lookups | 0.07 ms / 0.11 ms |
| Search + generate a finished 3-item Word quote | 0.03 s |

## Tests

```bash
make test
```

- `test_generator.py` — fills a template with new fields and line items, confirms every sentinel placeholder is gone and the new values (including an inserted product image) are present.
- `test_indexer.py` — indexes a small archive, checks extracted dates/prices/images, and confirms a second run re-indexes nothing (incremental by mtime).
- `test_search.py` — case-insensitive, first-spelling-wins part parsing; most-recent-quote-wins matching; missing parts are flagged, not errored.
- `test_dirty_archive.py` — the three deliberately-broken file types in the demo archive produce exactly the expected skip-report entries, and the clean files still index correctly alongside them.

## Roadmap

- PDF-only archives (some older quotes exist only as scanned/printed PDFs, not `.docx`).
- Fuzzy part-number matching for typos and near-duplicate part numbers.
- Optional LLM rescue-parsing of files flagged in the skip report, as an opt-in add-on layered on top of the deterministic extractor — not a replacement for it. Core extraction is deterministic on purpose: prices should be copied, never generated.

## Disclaimer + license

Photon Ridge Instruments is a fictional company created for this demonstration. All product data, imagery, and branding are generated by scripts in this repo. Any resemblance to real companies is coincidental.

MIT licensed — see [LICENSE](LICENSE).
