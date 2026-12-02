# v3.9 Public Decoder Score Audit

## Scope and evidence status
This milestone transcribes and independently recalculates rates from counts displayed on the ZKSF QEC decoder comparison page. The underlying Google 2026 Willow dataset is licensed CC BY 4.0 and hosted at Zenodo record 18896801. ZKSF states that it scored public shots and published decoder outputs using the Willow papers' method. Q-CORE did not download the 7.8 GB archive or per-shot files. Therefore this is a public-score audit, not a raw-data reproduction or independent validation of ZKSF's scoring.

## 2026 Willow distance-3 validation
ZKSF states 1,440,000 validation shots and reports wrong calls:
- AlphaQubit 2: 355,369
- Z-QEC Platinum: 360,135
- Z-QEC Gold: 363,104
- Z-QEC Gold, no chip data: 381,922
- Tesseract SI1000: 390,165
- Sparse Blossom SI1000: 411,382

Q-CORE computes error rates as wrong_calls / 1,440,000 and Wilson intervals as illustrative binomial intervals. The source does not expose run-clustered variance in this summary; interval assumptions are therefore limited.

## 2026 Willow distance-5 validation sample
ZKSF reports 9,600 same-shot validation sample (150 from each of 64 runs, across four patches, both bases, 10–150 rounds):
- AlphaQubit 2: 1,048
- Z-QEC Platinum: 1,097
- Z-QEC Gold: 1,097
- Tesseract calibrated: 1,154
- Z-QEC Gold, no chip data: 1,233
- Tesseract SI1000: 1,321
- Sparse Blossom SI1000: 1,593

This is a sample; ZKSF explicitly warns rates differ from its all-validation-shot table. Do not mix the two.

## Interpretation
The best raw count in these tables belongs to AlphaQubit 2, which was trained on the chip's own data. Z-QEC Platinum/Gold used different access regimes. Any fair decoder comparison should stratify by access to chip-specific training/calibration data and holdout protocol.

## What v3.9 does
- Preserves source-reported counts and training-access labels.
- Recalculates rate and Wilson intervals.
- Tests count validation and calculations.
- Keeps d3 full validation and d5 sample in separate records.
- Prohibits claims of raw-data reproduction.

## Next evidence gate
Obtain the 7.8 GB Zenodo release, inspect the archive README/schema, verify the publisher MD5, and independently reproduce one table from raw shots and decoder outputs.
