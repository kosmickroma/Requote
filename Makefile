setup:
	python3 -m venv .venv && .venv/bin/pip install python-docx streamlit pillow pytest

demo:
	.venv/bin/python scripts/make_assets.py
	.venv/bin/python scripts/make_template.py
	.venv/bin/python scripts/make_archive.py
	.venv/bin/python -c "from requote.indexer import build_index; print(build_index('archive','index.sqlite'))"

run:
	.venv/bin/streamlit run app.py

test:
	.venv/bin/pytest -q

bench:
	.venv/bin/python scripts/bench.py 2500
