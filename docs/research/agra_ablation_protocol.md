# AGRA source-span verification ablation protocol

## Modes

- **Mode A:** retrieval, graph structure, and evidence coverage; source-span verification outcomes
  are excluded from adaptive decisions. The witness assessment is marked `disabled_ablation`.
- **Mode B:** same policy and configured resource limits, with Phase 6 source-span assessments and
  contradiction/uncertainty information included in decisions.

Both modes use the same retrieval, graph, and candidate evidence services. The paired replay API
reuses the stored query, snapshot, supplied plan, and budgets. It rehydrates the source trace's
canonical retrieval spans and graph assertion IDs, feeds those observations into both arms, and
compares their emitted candidate streams. Only pairs with `candidate_stream_matched=true` qualify
for matched-candidate analysis. Phase 6 verification is re-executed with the current verifier
configuration, which must be recorded.

For a controlled comparison, provide benchmark plans annotated with required entities, directed
relations, qualifiers, minimum supporting passages, and source-group constraints. Record the
candidate evidence stream and replay it identically in both modes before comparing action sequence,
answer-ready handoff rate, abstention, evidence support, contradiction exposure, operation counts,
and latency. Report all exclusions and unmatched examples.

No performance result or superiority claim is made by the implementation.
