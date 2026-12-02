# Reproducible Q-CORE execution image.
# Python patch release is inherited from the official 3.13 slim image tag;
# scientific Python dependencies are pinned exactly in requirements-surface-code.lock.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /opt/qcore

COPY requirements-surface-code.lock ./requirements-surface-code.lock
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements-surface-code.lock

COPY . .

RUN python -c "import numpy, stim, pymatching; print('numpy', numpy.__version__); print('stim', stim.__version__); print('pymatching', pymatching.__version__)"

ENTRYPOINT ["python", "run_reproduction.py"]
CMD ["--output", "/output/run", "--distance", "3", "--rounds", "3", "--p", "0.003", "--calibration-shots", "2000", "--holdout-shots", "10000", "--calibration-seed", "20261203", "--holdout-seed", "20261204"]
