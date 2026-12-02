# v3.3 Research Findings — Evidence Snapshot

## 1. Neutral-atom logical performance
A 2025 npj Quantum Information article reports logical performance exceeding physical performance for several tested circuits on a neutral-atom system. The authors report 12x error reduction for Bell-state preparation and 15x average reduction in total variation distance for tested random circuits (10.5% physical vs 0.7% logical). They also report a materials-science prototype result up to 6x, described as non-fault-tolerant. The platform used a [[4,2,2]] code. These results are task- and protocol-specific, not a general architecture ranking.

## 2. Real-time decoding on superconducting hardware
A 2026 Nature Communications paper reports a scalable FPGA decoder integrated with Rigetti's Ankaa-2 system. It reports mean decoding time below one microsecond per round and a full response time of 9.6 microseconds for nine measurement rounds (6.5 microseconds decoding plus 3.1 microseconds communication/control). The stability experiment was run on eight qubits with up to 25 rounds. This highlights that decoder latency and control-loop integration are separate performance dimensions from logical error alone.

## 3. Fault-tolerant trapped-ion architecture
A September 2026 arXiv preprint reports an experimentally validated [[20,2,6]] C4-Helix architecture on Quantinuum Helios. It reports repeated QEC error of 4.6(+6.2/-2.6)e-5 per logical qubit per cycle and a two-logical-qubit Clifford error of 2.8(+1.0/-1.6)e-4, without postselection. This is a preprint and should be treated as E1 until peer review and independent replication are assessed.

## 4. MCOIN interpretation
The evidence suggests that meaningful progress is being demonstrated across more than one hardware modality. The most useful comparison is not "which platform wins?" but "which platform achieves a specified logical task with lower error, adequate throughput, acceptable resource overhead and independently reproducible evidence?"

## 5. Data limitation
The example JSON includes compact records for software demonstration. Some fields are illustrative or deliberately flagged for method verification; they are not a normalized leaderboard. In particular, do not treat an illustrative success count as raw source data. Replace it with actual trial counts from the paper's data repository before statistical comparison.
