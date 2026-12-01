# AGRA state model

Phase 7 instantiates the Phase 2 observable state without changing its mathematical definition:

`s_t = (q, E_t, G_t, V_t, C_t, B_t)`.

- `q` is the original query, snapshot, externally validated plans, and deterministic query features.
- `E_t` is deduplicated canonical retrieval evidence keyed by snapshot, document, chunk, and span interval.
- `G_t` contains only existing Phase 5 entity and assertion identifiers plus their original evidence spans.
- `V_t` contains Phase 6 relation assessments and evidence verification results. Mode A records that verification is disabled for the ablation; it does not read verdicts.
- `C_t` is the structured witness and sufficiency assessment. Unknown values remain `null`.
- `B_t` records hard limits, reserved/consumed operations, measured elapsed time, and unknown token/cost values.

Plans are structurally validated and snapshot-bound at the API. Validator name/version are recorded
as caller metadata; the current service does not authenticate a planner or validator identity.

The implementation's `RuntimeState` is the mutable execution state. `AGRAStateSnapshot` and
`AGRAControllerState` are immutable-at-the-boundary Pydantic snapshots used by traces and API
responses. Controller memory consists only of attempted action keys, failures, graph scan/depth,
and the current assessment freshness bit; these are visible in the snapshot.

No query plan means `plan_status=unavailable`, null plan-dependent features, and a permanently
closed complete-witness gate for that run. Retrieval is still allowed. The controller never
infers required entities, relations, or evidence constraints from the query.

Thresholds `0.8` sufficiency and `0.2` uncertainty are configurable, uncalibrated experimental
parameters. They are not probabilities or empirical findings. Mode A's explicit ablation gate
does not use Phase 6 verification outcomes and is not the full Phase 2 source-span gate.
