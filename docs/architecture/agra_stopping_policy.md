# AGRA stopping and abstention policy

`ANSWER` means the controller can hand a complete, auditable evidence package to Phase 8. It is not
a generated answer or final release. The handoff requires a complete supplied plan, exact graph
entity binding, every required relation obligation, required passage/source-group counts, and
canonical evidence/citation references. In Mode B it additionally requires source-resolved support,
no unresolved contradiction, uncertainty below the configured threshold, and the configured
sufficiency threshold.

Mode A is an explicit source-verification ablation. It tests a weaker structural/evidence-coverage
gate and reports `disabled_ablation`; results from this mode must not be described as passing the
full Phase 2 provenance gate.

`ABSTAIN` includes a reason code for exhausted iterations/time, exhausted actions, unavailable
verification, missing plan, or insufficient evidence. Failed operations are traced and never
treated as successful support. A missing plan cannot pass the witness gate, even if retrieval finds
relevant passages; the controller abstains once its configured action budget is spent.

Phase 8 owns grounded answer generation, claim-level citation checks, and final release.
