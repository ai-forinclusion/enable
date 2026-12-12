# A11y Agent — local entry points
PY ?= .venv/bin/python
export A11Y_DATA_SRC := 1

.PHONY: setup build-scan scan fix verify demo lint test clean

setup:                      ## install everything (Node tooling, demo app, Python agent)
	npm install
	cd demo-app && npm install
	python3 -m venv .venv && $(PY) -m pip install -q -e "agent[dev,llm,graph]"

build-scan:                 ## build the demo app with data-src="file:line" on every element
	cd demo-app && npm run build

scan: build-scan            ## PERCEIVE: axe + ARIA snapshot + lang/dir + Tab walk → reports/scan.json
	rm -f reports/agent-log.jsonl
	./scripts/with-preview.sh $(PY) -m a11y_agent.perceiver

fix:                        ## BUILD → PERCEIVE → LOCATE → FIX (diffs in reports/fixes/, working tree untouched)
	$(PY) -m a11y_agent.orchestrator --until FIX
	$(PY) -m a11y_agent.show_fixes

verify:                     ## full loop: … FIX → VERIFY (worktree, build, :4174, rescan, layout, critic) → RETRY → REPORT
	$(PY) -m a11y_agent.orchestrator --until REPORT
	@echo; echo "PR body: reports/pr-body.md · patch: reports/a11y-fix.patch"

demo:                       ## the pitch run: full loop, then the persona table and where everything is
	@start=$$(date +%s); $(MAKE) --no-print-directory verify; echo; echo "Full run: $$(( $$(date +%s) - start )) s"
	@echo; sed -n '/^| Page | Persona/,/^$$/p' reports/pr-body.md
	@echo "Open: reports/pr-body.md, reports/statement.md, reports/voice-preview.html, reports/a11y-fix.patch"

lint:                       ## ruff + mypy on the agent
	cd agent && $(abspath $(PY)) -m ruff check . && $(abspath $(PY)) -m mypy a11y_agent

test:                       ## unit + smoke tests
	cd babel-plugin-data-src && node --test
	cd site && node --test --experimental-strip-types lib/license.test.mts
	./scripts/with-preview.sh $(PY) -m a11y_agent.perceiver >/dev/null
	./scripts/with-preview.sh $(PY) -m pytest -q agent/tests

clean:
	rm -rf reports/* demo-app/dist
