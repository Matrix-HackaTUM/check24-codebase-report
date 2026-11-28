PYTHON ?= python3
PY := .venv/bin/python

ARTEMIS := https://github.com/ls1intum/Artemis.git
KEYCLOAK := https://github.com/keycloak/keycloak.git
THINGSBOARD := https://github.com/thingsboard/thingsboard.git

REPO ?= artemis
URL_artemis := $(ARTEMIS)
URL_keycloak := $(KEYCLOAK)
URL_thingsboard := $(THINGSBOARD)

.PHONY: setup run-artemis run-keycloak run-thingsboard run-all rerun-check site-data site serve bonus

setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -q -r requirements.txt
	@command -v git >/dev/null || { echo "missing: git"; exit 1; }
	@command -v scc >/dev/null || { echo "missing: scc (https://github.com/boyter/scc/releases)"; exit 1; }
	@echo "setup ok"

run-artemis:
	$(PY) -m analyzer $(ARTEMIS) --out out/artemis/

run-keycloak:
	$(PY) -m analyzer $(KEYCLOAK) --out out/keycloak/

run-thingsboard:
	$(PY) -m analyzer $(THINGSBOARD) --out out/thingsboard/

run-all: run-artemis run-keycloak run-thingsboard

rerun-check:
	rm -rf cache/parse cache/history
	$(PY) -m analyzer $(URL_$(REPO)) --out out/$(REPO)/
	rm -rf cache/rerun-check && mkdir -p cache && cp -R out/$(REPO) cache/rerun-check
	$(PY) -m analyzer $(URL_$(REPO)) --out out/$(REPO)/
	$(PY) -m analyzer.compare cache/rerun-check out/$(REPO)

bonus:
	$(PY) -m analyzer.snapshot $(REPO)
	$(PY) -m analyzer x --out out/$(REPO)/ --stage drift
	$(PY) -m analyzer x --out out/$(REPO)/ --stage summary
	$(PY) -m analyzer x --out out/$(REPO)/ --stage export

site-data:
	$(PYTHON) -m analyzer.site_data

site: site-data
	cd web && npm install --silent && npm run build

serve: site
	cd web/dist && $(PYTHON) -m http.server 8093
