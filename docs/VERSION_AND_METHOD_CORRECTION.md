# v3.8 — Dataset Version and Scientific Interpretation Correction

## Dataset version correction
The Nature paper cites the all-version DOI `10.5281/zenodo.17566521`. That DOI resolves to the latest Zenodo release, version 2.0.0, record DOI `10.5281/zenodo.18896801`, a 7.8 GB archive with 2026 surface-code data and 2025 colour-code data. The older v1.0.0 record DOI `10.5281/zenodo.17566522` is a 127.8 MB archive containing distance-5 surface-code and colour-code memory experiment data from 2025. These are not interchangeable. The v3.6 acquisition target was the smaller legacy release and is insufficient for the full distance-7 2026 surface-code headline result.

## Scientific interpretation correction
The paper distinguishes:
- RL steering alone: 2.4× improvement in LER stability and 24% average LER reduction in the injected-drift experiment.
- RL plus complementary decoder steering: 3.5× stability improvement and 31% average LER reduction.
- RL fine-tuning after conventional calibration and expert tuning: about 20% additional LER suppression in the distance-5 code runs.
These values describe different comparisons and must not be collapsed into one claim.

## RL method from the paper
The authors define a multi-objective surrogate objective from QEC detector events, exploit a sparse factor-graph dependency between detectors and control parameters, and use parameter-exploring policy gradients. Robustness techniques include PPO, entropy regularization, replay buffer and gradient masking for Monte Carlo gradient variance reduction. The implementation is proprietary; the paper points to Supplementary Information VIII for mathematical details.

## Acquisition status
The latest dataset is 7.8 GB. The new downloader checks available disk space before acquisition, streams data to a temporary file, validates exact byte size and publisher MD5, computes SHA-256, checks ZIP integrity and rejects unsafe archive paths. It does not claim successful acquisition until all checks pass.
