#!/usr/bin/env sh
set -eu
OUT="${1:-/output/benchmark_matrix}"
mkdir -p "$OUT"
python -c "import numpy, stim, pymatching; print('numpy='+numpy.__version__); print('stim='+stim.__version__); print('pymatching='+pymatching.__version__)"
python run_benchmark_matrix.py --output "$OUT" --run
python analyze_benchmark_matrix.py "$OUT" --output "$OUT"
