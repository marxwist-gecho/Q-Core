# Record schema (v3.4)
Required fields: record_id, status, platform, device, logical_task, qec_mode, postselection, metric, unit, protocol_id, evidence_level, source_url, source_type, primary_source_verified, raw_observations_available.
Statuses: VERIFIED, QUALITATIVE_ONLY, QUARANTINED.
Optional quantitative fields must be finite probabilities in [0,1]. Binomial successes/trials require `raw_observations_available=true`.
