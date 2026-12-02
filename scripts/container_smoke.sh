#!/usr/bin/env sh
set -eu
OUT="${1:-/output/smoke}"
python -c "import numpy, stim, pymatching; print('numpy='+numpy.__version__); print('stim='+stim.__version__); print('pymatching='+pymatching.__version__)"
python run_reproduction.py --output "$OUT" --distance 3 --rounds 3 --p 0.003 --calibration-shots 100 --holdout-shots 500 --calibration-seed 20261203 --holdout-seed 20261204
python audit_reproduction.py "$OUT"
