# Mathematical validation plan

## Identification and treatment matrix

Use a preregistered factorial crossing **original-span provenance gate** with **adaptive versus fixed stopping**. In shared replay, expose each arm to the same ordered candidate prefixes, paths, original text, generated plans, candidate drafts and verifier input allowance. Frozen prefix-level drafts can be evaluated without letting a policy look ahead. Replay counts only work an arm would request. Hold text entailment and ordinary claim citation checks common. The graph-provenance treatment alone binds an edge to and checks its original span, and uses that verdict in witness eligibility. For the direct H4 test use common saved drafts and measure correctness with complete valid citations over all eligible queries, including where a variant withholds release. Compare edge-only and endpoint citation controls. In live trials, routes may diverge and costs are measured.

Use arm labels V1–V6 here to distinguish the requested ablations from actions and Phase 1 baseline IDs.

| Ablation | Intervention and isolation |
|---|---|
| V1 Full AGRA | Rules, graph, span verification, score, contradiction gate and adaptive stop |
| V2 Without source-span verification | Bypass original-span edge gating and any derived feature from that check. Keep graph candidates and text claim verification, and compare unverified edge reliance against independent auditing. Cross with adaptive/fixed stop. |
| V3 Without graph expansion | Text-only retrieve with same corpus and caps. Transfer allowable budget to text actions under a frozen mapping. Compare fixed versus targeted expansion separately at equal edge limits. |
| V4 Without sufficiency score | Disable aggregate and per-witness scalar threshold and routing features derived from the scalar. Keep mandatory hop, edge, uncertainty and release gates. |
| V5 Fixed stopping | Suppress early drafting until frozen search quota or feasible exhaustion, then apply the arm's gates with reserved finalization allowance. Meter rounds separately from backend calls. If the final draft check fails, abstain under fixed stop instead of starting a new search. Cross with V2. |
| V6 Without explicit contradiction handling | Disable separate conflict resolution, routing and veto, including release-time counterevidence veto. Retain positive local entailment and scope checks. Use offline evaluation and independent contradiction labels. |

Fix allowed data, index, graph, generator, prompts and comparable core capacities. Compare matched caps, report actual usage, and use a matched verifier-compute control over generic text when estimating provenance signal value apart from extra inference. Never expose gold decompositions or corruption labels to the controller. An oracle-hop diagnostic is separately labeled. Include fixed depth, global sufficiency, generated-hop HALT-style, graph baseline, iterative text and Phase 1 routing baselines. Use MuSiQue native pools for coverage and abstention, 2Wiki for edge audits, and HotpotQA fullwiki for transfer. Report open-corpus and curated results separately.

## Validation targets and statistical analysis

| Component | Validation and failure diagnostics |
|---|---|
| State and budget | Hand-check traces for missing plans, missing pointers, duplicate evidence, stale drafts, exhaustion and timeouts. Audit action legality, nonnegative resources and termination. |
| Routing and graph | RQ1 at matched mean calls and RQ3 at matched edges. Stratify by predicted and annotated complexity, search stalls, linker errors and unreachable paths. |
| Original-span verifier | Independently label natural and controlled wrong offsets, entity swaps, time and polarity changes, and valid alternative supports. Report per-class precision/recall and process-level false release risk. |
| Sufficiency and stopping | Annotate prefix adequacy, analyze lost witnesses and wrong merges, record over- and under-retrieval. Test RQ2 F1 noninferiority and call reduction jointly, and RQ4 grounded-correct yield. |
| Cost and abstention | RQ5 online and amortized frontier, RQ6 risk–coverage and false acceptance/abstention at matched coverage. Compare uncertainty against independent outcome adjudication. |

Freeze grouped train, calibration, model-selection and held-out evaluation splits. Predefine primary contrasts, alpha, F1 noninferiority margin $\delta>0$, operating budgets and sample size from development-only variability. For H2 require a one-sided lower confidence bound on paired F1 difference above $-\delta$ and an upper bound on paired mean calls difference below zero, using locked directions and significance levels. For H4 test paired yield differences and the provenance-by-stopping interaction on the additive outcome scale. Report effects and 95% paired cluster-bootstrap intervals over question families or article groups. Report Holm-adjusted inference across confirmatory contrasts, with each H2 intersection-union conclusion requiring both endpoints. Report robustness across independent seeds or repeated API runs, preserving shared seeds and instances for paired analysis. Record timeouts and attempted work for every eligible query.

Calibrate relation scores and whole-witness sufficiency separately on grouped held-out development examples when reporting probabilities. Report Brier score, reliability curves with counts, fixed-bin ECE with uncertainty, and cross-dataset transfer. Treat proxy uncertainty as an operational signal until event calibration is demonstrated. Include risk–coverage, model disagreement and confidence-stratified failure samples. Two blinded independent reviewers adjudicate claim support and conflicts under a frozen protocol. Separate evidence and evaluator failures from generation failures. Release manifests with snapshots, thresholds, seeds, scorer versions, trace semantics, compute settings and analysis scripts in the experimental phase. [Phase 1 hypotheses](hypotheses.md) · [Metrics](evaluation_metrics.md)
