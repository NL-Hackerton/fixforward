PY ?= .venv/bin/python
TICKETS ?= 0
RUNS ?= 1

.PHONY: install data setup setup-amp demo bench ablation replay results test

install:
	uv venv -q --python 3.12 .venv
	uv pip install -q --python $(PY) -e '.[dev]'

data:
	$(PY) data/generate.py

setup: data
	$(PY) scripts/setup_meko.py

setup-amp: data
	$(PY) scripts/setup_meko.py --amp

demo:
	$(PY) -m uvicorn fixforward.web.app:app --port 8000

bench:
	for i in $$(seq 1 $(RUNS)); do \
	  $(PY) -m fixforward.run --mode baseline --limit $(TICKETS) --no-db --label bench-baseline-$$i && \
	  $(PY) -m fixforward.run --mode meko --limit $(TICKETS) --no-audit --label bench-meko-$$i ; \
	done
	$(PY) -m fixforward.bench --baseline $$(ls -d results/bench-baseline-*) --meko $$(ls -d results/bench-meko-*) --out results/bench

ablation:
	$(PY) -m fixforward.run --mode meko --segment learn --governance none --graduate-after 999 --no-audit --label abl-no-memory
	$(PY) -m fixforward.run --mode meko --segment learn --governance store_all --graduate-after 999 --no-audit --label abl-store-all
	$(PY) -m fixforward.run --mode meko --segment learn --reviewer-error 0.2 --graduate-after 999 --no-audit --label abl-reviewer-20
	$(PY) -m fixforward.run --mode baseline --docs docs_large --no-db --label abl-baseline-60docs

replay:
	$(PY) scripts/replay_github.py

results:
	$(PY) scripts/write_results.py --baseline results/baseline-1 results/baseline-2 --meko results/meko-1 results/meko-2 \
	  --ablation "Baseline: 12 docs in every prompt=results/baseline-1" "Baseline: 60 docs in every prompt=results/abl-baseline-60docs" \
	  "Meko retrieval, no fix memory=results/abl-no-memory" "FixForward (review gate)=results/meko-1" \
	  "FixForward, 60 docs in the knowledge base=results/abl-meko-60docs" \
	  "Store every answer, no review=results/abl-store-all" "Simulated reviewer error 20% (same seeded draws, see notes)=results/abl-reviewer-20" \
	  "Simulated reviewer error 50% (same seeded draws, see notes)=results/abl-reviewer-50" \
	  --replay results/replay/baseline-1.json results/replay/meko-1.json --gaps results/meko-1/gaps.json

test:
	$(PY) -m pytest -q
