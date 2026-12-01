# AGRA deterministic baseline policy

`RuleBasedAGRAPolicy` selects one action from the observable `PolicyContext`:

1. Select answer-ready only if the current, non-stale complete witness passes.
2. Abstain when iteration or elapsed-time budget is exhausted.
3. In Mode B, verify the lexicographically first untried matched assertion before retrieval.
4. Reassess when evidence has changed and a reassessment action remains.
5. Expand one deterministic graph seed at a time when evidence exists. If needed, perform one
   bounded entity scan and match only existing graph entities to query/retrieved text or plan IDs.
6. Otherwise choose one legal text retrieval route. Precise entity signals favor sparse; comparison,
   temporal, and multi-hop plan features favor hybrid; paraphrase-heavy wording favors dense.
   Remaining legal routes are tried in a fixed fallback order.
7. Abstain when no useful untried action remains.

Action keys prevent repeated identical operations. Hybrid consumes the hybrid counter and both
underlying dense/sparse counters. The policy is deterministic for identical state and configuration.
It is a baseline and has not been validated for predictive accuracy or calibrated.
