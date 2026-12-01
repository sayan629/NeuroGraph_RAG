# AGRA action space

The controller uses the following typed actions from `app.schemas.agra`:

| Action | Existing service | Reserved budget | Output |
| --- | --- | --- | --- |
| `DENSE_RETRIEVE` | Phase 4 `RetrievalService.search("dense", ...)` | one dense call and iteration | canonical span references |
| `SPARSE_RETRIEVE` | Phase 4 `RetrievalService.search("sparse", ...)` | one sparse call and iteration | canonical span references |
| `HYBRID_RETRIEVE` | Phase 4 hybrid search | one hybrid, dense, sparse call and iteration | canonical span references |
| `GRAPH_EXPAND` | Phase 5 `GraphQueryService` | one expansion and iteration | existing entities/assertions and source spans |
| `VERIFY_EVIDENCE` | Phase 6 relation verifier, Mode B only | one verification operation and iteration | assessment/result identifiers and structured findings |
| `REASSESS_EVIDENCE` | Phase 7 witness evaluator | one iteration | refreshed structured sufficiency |
| `ANSWER` | Phase 7 terminal decision | no operation budget | answer-ready Phase 8 handoff |
| `ABSTAIN` | Phase 7 terminal decision | no operation budget | reason-coded abstention |

Each attempted nonterminal action consumes its reservation even when it fails. Action traces record
parameters, rationale, output references, timestamps, status, and error code. No action generates
natural-language answers.

`AGRAActionPolicy` is the extension boundary. `RuleBasedAGRAPolicy` is the deterministic baseline;
no learned policy or reward model is included.
