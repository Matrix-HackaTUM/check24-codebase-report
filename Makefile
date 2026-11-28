PYTHON ?= python3
PY := .venv/bin/python
ARTEMIS := https://github.com/ls1intum/Artemis.git

.PHONY: setup run-artemis rerun-check

setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -q -r requirements.txt
	@command -v git >/dev/null || { echo "missing: git"; exit 1; }
	@command -v scc >/dev/null || { echo "missing: scc (https://github.com/boyter/scc/releases)"; exit 1; }
	@echo "setup ok"

run-artemis:
	$(PY) -m analyzer $(ARTEMIS) --out out/artemis/

rerun-check:
	rm -rf cache/parse
	$(PY) -m analyzer $(ARTEMIS) --out out/artemis/
	rm -rf cache/rerun-check && mkdir -p cache && cp -R out/artemis cache/rerun-check
	$(PY) -m analyzer $(ARTEMIS) --out out/artemis/
	$(PY) -m analyzer.compare cache/rerun-check out/artemis
