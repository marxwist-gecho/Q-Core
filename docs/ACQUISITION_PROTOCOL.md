# v3.6 Acquisition & Reproducibility Protocol

## Pinned target
Google Quantum AI, *Data for Reinforcement Learning Control of Quantum Error Correction*, Zenodo version 1.0.0, DOI 10.5281/zenodo.17566522. Zenodo lists a 127.8 MB ZIP, MD5 `31de3a1130689afddc384e59fec4d1bd`, CC BY 4.0. Its landing page describes distance-5 surface-code and colour-code memory experiments on Willow.

A newer 2.0.0 release is listed at 7.8 GB. Do not mix versions or silently substitute one for the other.

## Acquisition
```bash
python -m qcore.acquire
```
The downloader writes a temporary `.part` file, verifies the publisher-listed MD5 and ZIP integrity, checks member paths against traversal, then promotes the file to its final name. After verification:
```bash
python -m qcore.acquire --extract-to acquisition/extracted
```

## After extraction
1. Inspect the archive README before interpreting any data.
2. Record archive SHA-256, extracted file inventory, file sizes and schema.
3. Identify the exact table/file and published statistic to reproduce.
4. Reproduce only one explicitly described metric with a script and tests.
5. Compare against the publication with matching code distance, basis, decoder, postselection, shots and uncertainty.
6. Have a human reviewer sign off the protocol and discrepancies.

## Status in this release
Download attempted in the execution environment but blocked because DNS could not resolve `zenodo.org`. No archive was acquired, checksum verified, extracted, or scientifically reproduced. The acquisition target is therefore `PENDING_DOWNLOAD`. This release provides a tested acquisition harness, not a reproduced scientific result.

## Security
ZIP member path traversal is rejected. MD5 is checked only because it is the checksum published in the Zenodo listing; SHA-256 is additionally computed locally after successful acquisition. A checksum confirms byte identity relative to a reference digest; it does not prove authenticity of the source, correctness of the science, or completeness of the dataset.
