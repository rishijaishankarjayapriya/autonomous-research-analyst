PYTHON ?= python3
export PYTHONPATH := src

.PHONY: test demo benchmark seed serve docker clean
test:
	$(PYTHON) -m unittest discover -s tests -v
demo:
	$(PYTHON) -m research_analyst demo
benchmark:
	$(PYTHON) -m research_analyst benchmark
seed:
	$(PYTHON) -m research_analyst --db research.db seed
serve:
	uvicorn app.main:app --reload --port 8000
docker:
	docker build -t autonomous-research-analyst . && docker run --rm -p 8000:8000 autonomous-research-analyst
clean:
	rm -rf research.db __pycache__ src/research_analyst/__pycache__ tests/__pycache__
