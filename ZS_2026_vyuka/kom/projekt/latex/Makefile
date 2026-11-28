.PHONY: all verify clean

all: projekt.pdf

projekt.pdf: projekt.tex $(wildcard obrazky/*.png) $(wildcard obrazky/*.pdf)
	latexmk -xelatex -interaction=nonstopmode -halt-on-error projekt.tex

verify:
	python3 skripty/overit_analyzu.py

clean:
	latexmk -c projekt.tex
