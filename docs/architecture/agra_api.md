# AGRA API

All routes are under `/api/v1/agra` and use typed Pydantic contracts.

| Method and path | Purpose |
| --- | --- |
| `POST /run` | Execute bounded AGRA; returns answer-ready handoff or abstention |
| `POST /replay` | Re-run stored request, optionally as paired Mode A/B |
| `GET /runs/{run_id}` | Fetch run summary |
| `GET /runs` | Paginated history (`limit` 1–100) |
| `GET /runs/{run_id}/trace` | Fetch persisted execution trace |
| `GET /config` | Policy, mode, threshold, and budget configuration |
| `GET /health` | PostgreSQL-backed controller/history readiness |

Mode B can still retrieve when the verifier is unavailable, but cannot use an unverified relation to
pass the witness gate. Replay responses state their match scope and limitations; exact run replay is
reported false when verification and timing are recomputed. Paired replay compares candidate streams
rehydrated from the source trace and sets `candidate_stream_matched` from canonical output IDs. No
route performs Phase 8 answer generation.
