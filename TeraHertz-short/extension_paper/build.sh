#!/bin/sh
# Regenerate numbers and figures from teramove_ext/results, then compile main.tex.
cd "$(dirname "$0")/../.." && PYTHONPATH=. .venv/bin/python -m teramove_ext.make_paper || exit 1
cd TeraHertz-short/extension_paper && tectonic --keep-logs main.tex
