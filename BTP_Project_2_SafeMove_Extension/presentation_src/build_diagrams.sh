#!/bin/sh
# Render the TikZ diagrams (shared with the report) to PNG for the slides.
# Usage: sh build_diagrams.sh   (run inside presentation_src/)
set -e
cp ../report_src/diagrams/*.tex btpdiag.sty diagrams/
cd diagrams
for f in *.tex; do
  case "$f" in *_sa.tex) continue;; esac
  n="${f%.tex}"
  sed "s|% ... diagram body ...|\\\\input{$f}|; /begin{tikzpicture}\[node distance/d; /end{tikzpicture}/d" ../diagram_template.tex > "${n}_sa.tex"
  pdflatex -interaction=nonstopmode -halt-on-error "${n}_sa.tex" > /dev/null || { echo "FAILED $n"; exit 1; }
  pdftoppm -r 300 -png -singlefile "${n}_sa.pdf" "$n"
done
rm -f *.aux *.log
