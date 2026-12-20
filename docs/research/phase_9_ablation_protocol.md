# Phase 9 Ablation Protocol

Production AGRA defaults remain unchanged. Each row is an explicit experiment-only configuration.
Keep all parameters constant except the named intervention. Pair examples when the replay contract
allows it; record unavailable switches rather than approximating silently.

| ID | Intervention | Isolation condition and status |
|---|---|---|
| A1 | Disable graph expansion. | Require an explicit experiment configuration; match retrieval budget, candidates, plan and other actions. |
| A2 | Disable source-span verification (Mode A). | Pair with A3 only under Phase 7 candidate-stream eligibility. |
| A3 | Enable source-span verification (Mode B). | Reference arm for A2; record verifier build/configuration. |
| A4 | Disable contradiction assessment. | Run only if independently switchable without changing Phase 7 production semantics; otherwise pending. |
| A5 | Replace adaptive stopping with a preregistered fixed depth. | Preserve action inventory, candidate stream and budget; document this as a fixed-depth comparator. |
| A6 | Disable independent-source assessment. | Run only if independently switchable; otherwise pending. |
| A7 | Compare a frozen retrieval budget grid. | Declare values on development data before test; report quality-cost curves. |

A1–A7 have not been executed. Where existing APIs cannot independently disable a component while
preserving other settings, the ablation remains unavailable. No approximate intervention is
presented as an isolated causal effect.
