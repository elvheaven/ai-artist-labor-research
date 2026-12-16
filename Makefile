PYTHON ?= python

.PHONY: all full paper test clean

all:            ## audit + paper tables/figures + tests
	$(PYTHON) run_all.py

full:           ## also the Appendix benchmark demo and notebook
	$(PYTHON) run_all.py --full

paper:          ## also compile paper/main.pdf
	$(PYTHON) run_all.py --pdf

test:
	$(PYTHON) -m unittest discover -s tests -v

clean:
	rm -f paper/*.aux paper/*.bbl paper/*.blg paper/*.log paper/*.out
