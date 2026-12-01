# Phase 8 claim model

Each `PlannedAnswerClaim` has a stable plan-derived ID, claim key, plan ID, required
relation key, structured subject/predicate/object and aliases, qualifiers, assertion IDs,
minimum passage and independent source-group counts, criticality, and verification flag.
The plan is the externally validated Phase 7 plan selected by the complete witness.

Each generated claim must map one-to-one to a required key. Missing, duplicate, or added
keys cause generation failure. Evidence IDs must belong to that relation's eligible
candidate set. The engine never infers missing intermediate relations or creates a plan
from natural language. Multi-hop answers are represented as separate relation claims and
released only when all required claims pass.

`AnswerClaim` records claim text and proposition, verification status, citation/result IDs,
and exclusion rationale. Evidence that is related but not verified as supporting is retained
with an ineligible status and cannot satisfy the claim's count or diversity requirements.
