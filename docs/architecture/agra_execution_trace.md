# AGRA execution trace and persistence

Each run produces `AGRAExecutionTrace` with run/query/snapshot/mode, policy/configuration versions,
initial/final state, ordered action records, resource use, errors, timing, and terminal rationale.
Trace state stores canonical identifiers and span offsets; it does not store complete document text.

`agra_runs` is the PostgreSQL history table. It stores the validated request for replay and the
generation-independent trace. The immediate run response can include Phase 6 source verification
content in its answer-ready handoff; this content is deliberately not copied to persistent trace
history. `GET /runs/{id}` returns a summary, and `GET /runs/{id}/trace` returns the persisted trace.

Replay uses the original query, snapshot, supplied plan, and budget. Retrieval span references and
graph assertion IDs recorded by the source run are rehydrated from that snapshot and replayed as
observations. Paired ablation feeds those observations into both modes and compares emitted
canonical candidate streams; the API reports the result. Single-run replay reports
`replay_exact=false`, source and current policy/config versions, and known limitations because
verification is re-executed and timing differs.
