# State and action definition

Use $s_t=(q,E_t,G_t,V_t,C_t,B_t)$ augmented by bounded controller memory
$(t,x_t,H_t,F_t,L_t,Y_t,\omega_t)$. The primary tuple remains the interface.

| State | Contents and role |
|---|---|
| $E_t$ | Active ranked, deduplicated retrieved passages and references with retrieval channel, ranks, source group, available spans and context eligibility. Archived observations remain in history. |
| $G_t$ | Discovered candidate subgraph of $G$ including edge keys and source references. Candidate edges may guide discovery even when unverified. |
| $V_t$ | Span and hop judgments keyed by normalized claim, exact span set, binding and scorer version. Record verdict, raw scores, calibration status and unresolved conflicts. |
| $C_t$ | Derived witness set summary, sufficiency score, hop supports, relevancy, redundancy, source diversity, uncertainty, unresolved hop IDs and material contradictions. Recomputed after updates using bounded local aggregation. |
| $B_t,t$ | Remaining vector budget and number of attempted controller operations. |
| $x_t,H_t$ | Initial complexity signals (entities, ambiguity, comparison/temporal constraints, predicted depth) and versioned nonempty plan family on successful analysis. Plans contain typed relations or other obligations with shared variable bindings. |
| $F_t,L_t$ | Graph frontier and visited edge IDs, canonicalized attempted work keys, rerank epochs, source groups, failures and observably relevant cache state. Block equivalent repeats within an evidence epoch. |
| $Y_t,\omega_t$ | Current draft with claims, citation candidates and final check status tied to evidence/plan epoch, plus explicit scope indicators and last failure. Invalidate stale drafts on material evidence, binding, or context changes. |

Initial analysis considers only $q$ and the declared corpus scope. The reference uses a frozen question-derived plan family and updates variable bindings and verification results online. A plan repair extension must be bounded, versioned and reported as a separate experimental choice. A decomposition failure has an explicit unsupported-plan status. Text-only retrieval can still run if useful, but answer eligibility requires a valid nonempty plan. State retains progress and budget signals sufficient for the reference policy to act without peeking at hidden labels. This is an observed summary of a partially observed process. A Markov assumption for learning requires separate validation.

| Action | Preconditions | Output and charge |
|---|---|---|
| Dense | Legal query or bounded unresolved-hop rewrite and available index, untried key | Ranked passage IDs plus scores, one backend search |
| Sparse BM25 | Same query legality and lexical index | Ranked IDs plus scores, one search |
| Hybrid | Both channel calls and fusion fit, compatible snapshots | Union and rank fusion, charge both backend calls and merge work, one controller round |
| Graph expand | In-scope seeds or frontier, unvisited edges, depth and visit allowance | Bounded neighbors, edge keys, provenance metadata, optionally fetched permitted source passages. All accesses counted |
| Verify | Retrieved original span or bounded evidence set, canonical claim and current version, pending work | Updated relation, hop or conflict verdicts. A provenance pointer alone is insufficient. Draft-critical checks occur in the draft operation |
| Rerank | Evidence pool or evaluation target has changed, candidate cap | New ordering and context eligibility using the same stable IDs. Invalidate stale draft if context changes |
| Draft and check | Evidence gate passes, no current accepted draft, untried epoch and legal reserved finalization work | Private answer draft, atomized mandatory claims, exact citations and final check. One nonterminal round including reader and verifier costs |
| ANSWER | Current draft passed final release gate | Verified citations and response |
| ABSTAIN | No eligible answer and stop logic selects a terminal reason | Reason code |

Search, graph expansion, verification and reranking are sequential actions. Hybrid and draft/check are bounded composites with per-suboperation accounting. Selection first applies hard legality and then scores the remaining actions. Drafting is a private RETRIEVE subaction so a failed draft can redirect retrieval without publicly asserting an answer. Budget checks include scorer and fetch work, and any partial success follows the frozen action contract. [Reference policy](adaptive_policy_design.md)
