# Evidence assessment

For a relation run define:

- `N`: all graph evidence references loaded for the assertion.
- `R`: references whose canonical source tuple, normalized offsets, and original excerpt validate. A valid withdrawn reference counts as historically valid here.
- `A`: active, resolved references eligible for verification; withdrawn references are excluded.
- `S`, `C`, `I`, `U`: active references classified supported, contradicted, insufficient, and uncertain.
- `X = N - A`: evidence unavailable for the active assessment, including invalid or withdrawn references.
- `G`: distinct non-null source groups among the active resolved references.

The deterministic component features are:

```text
supporting_evidence_count     = S
contradicting_evidence_count  = C
insufficient_evidence_count   = I
uncertain_evidence_count      = U
unavailable_evidence_count    = X
provenance_validity           = R / N       (null when N = 0)
evidence_coverage             = A / N       (null when N = 0)
support_score                 = S / A       (null when A = 0)
contradiction_score           = C / A       (null when A = 0)
uncertainty_score             = U / A       (null when A = 0)
evidence_diversity            = |G| / A     (null when A = 0)
```

`distinct_source_group_count = |G|` and `active_evidence_count = A` expose the diversity denominator. These are passage-composition and provenance-coverage features, not calibrated probabilities or factuality scores. If all valid evidence is withdrawn, active coverage and verifier ratios are null rather than invented zeros. Insufficient evidence is not relabeled as uncertainty. Confidence from another verifier, if later added, remains a separate field and requires its own aggregation rule.

For class aggregation, mixed support and contradiction has priority over either label alone. A single supported source plus many uncertain passages remains `SUPPORTED` with all component counts exposed; it is not a claim of calibrated sufficiency. The answerability gate and AGRA control are outside Phase 6.
