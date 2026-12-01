# Phase 6 verification design

## Audit scope and outcome

This design reviewed the Phase 1 research foundation, literature review, and hypotheses; the Phase 2 AGRA formulation, provenance model, and evidence sufficiency rules; the Phase 3 infrastructure and validation record; the Phase 4 retrieval, document, and source-span contracts; and the Phase 5 graph schema, pipeline, provenance, API, and validation record. The audit also inspected the SQLAlchemy Core tables, Alembic revisions, document and graph stores, graph query service, FastAPI wiring, Pydantic contracts, configuration, and existing unit and live integration test conventions. Phase 6 implementation is complete according to this design; actual validation is recorded in `phase_6_validation.md`.

The existing stack is Python 3.12, FastAPI, Pydantic v2, SQLAlchemy Core, Alembic, PostgreSQL, and Neo4j as a derived graph projection. API and service code uses typed Pydantic contracts, dependency wiring through `app.state`, bounded paginated reads, generic external-service errors, structured logging, and pytest. PostgreSQL remains authoritative for documents, graph assertions, graph evidence, and verification history.

**No blocking schema conflict was found.** Phase 4 defines canonical source identity as `(snapshot_revision, document_id, chunk_id, start_char, end_char)`. `start_char` and `end_char` are half-open Unicode code-point offsets into the normalized chunk. Phase 5's `source_span_id` is a deterministic UUIDv5 alias derived from that tuple and must never replace canonical resolution. Phase 5 evidence additionally records original extracted-text offsets and the exact original excerpt.

One service-contract gap was additive: `DocumentStore.resolve_span` returns normalized chunk text or `None`, so it cannot return original citation text or distinguish stale, missing, withdrawn, and malformed references. Phase 6 adds a structured original-source resolver and leaves the existing retrieval method and public pointer unchanged. The resolver independently recomputes the Phase 4 normalization map from the stored original extracted text and validates both normalized and original coordinates. It does not trust graph projections, request-supplied text, or denormalized excerpts as source authority.

The snapshot schema has publication time but no separate retirement status. A source is active when its snapshot is published and its document has no `withdrawn_at`. A withdrawn document remains historically resolvable for audit, but its evidence is classified `SOURCE_UNAVAILABLE` for current support and cannot contribute to active relation assessment. Unpublished snapshots are not resolvable through the verification API.

The project has no authentication or authorization middleware. Phase 6 follows the current API convention, accepts no credentials, bounds every batch and page, and never includes configured secrets in a response. Deployment access control remains an existing application-wide concern, not a new verification-specific schema.

## Architecture and source resolution

The verification path is:

1. Validate a request containing a graph assertion ID and a canonical source-span reference. For direct evidence requests, confirm that the reference matches one `graph_relation_evidence` row for that assertion. Relation requests load all of the assertion's PostgreSQL evidence rows.
2. Resolve each reference with the canonical tuple through PostgreSQL joins across the published snapshot, document revision, document, and chunk. Verify the assertion and evidence snapshot/document/chunk identity.
3. Validate the normalized interval against the immutable normalized chunk and document coordinates. Check chunk digest, normalized document slice, code-point lengths, the stable span alias, and any caller-supplied expected offsets or text.
4. Rebuild the grapheme-aware normalization map using the existing `mapped_normalization` function. Map the normalized chunk-relative interval through the chunk's absolute document offsets and require the result to reproduce the stored original offsets and original extracted-text slice. Never repair offsets or substitute a similar passage.
5. Return a structured resolution outcome. Valid, published, non-withdrawn references are active. Valid references to withdrawn documents retain their historical text and pointer in the audit result but are marked withdrawn and are ineligible as positive evidence. Missing, cross-snapshot, cross-document, unpublished, malformed, stale, or excerpt-mismatched references fail closed with a typed error code.

Offsets are Python/PostgreSQL Unicode code-point offsets, half-open, relative to normalized chunk text. Phase 5's `original_start_offset` and `original_end_offset` are half-open code-point positions in the concatenated original extracted text; they are not byte positions, PDF glyph coordinates, or JavaScript UTF-16 indices. NFC composition and CRLF normalization can make original and normalized offsets differ. An empty source span is invalid. Punctuation and whitespace inside a nonempty interval are preserved exactly. No normalized text is returned in the `exact_source_text` field.

## Input and output contracts

Contracts use UUIDs internally, ISO timestamps, snake_case fields, finite optional numeric scores, and Pydantic `extra="forbid"` for request/result boundaries. The implementation defines:

- `SourceSpanReference`: assertion evidence ID where applicable, snapshot revision, document ID, chunk ID, deterministic `source_span_id` alias, normalized `start_char`/`end_char`, expected original offsets, and optional expected exact source text. The tuple is canonical; the alias and expectations are validated.
- `EvidenceVerificationRequest`: assertion ID plus one exact `SourceSpanReference`. The assertion's subject, predicate, object, qualifiers, and aliases are loaded from PostgreSQL; client-provided values cannot redefine them.
- `EvidenceVerificationResult`: stable verification ID within a run, run ID, assertion and canonical source identity, both offset systems, authoritative exact source text when resolved, method/model/config metadata, optional uncalibrated score, classification, support kind, execution time, and structured error data.
- `EvidenceSupportAssessment`: one passage's support classification, directness, explanation, and method output.
- `RelationSupportAssessment`: aggregate classification, source-preserving individual verification IDs, supporting/contradicting/insufficient/uncertain/unavailable counts, provenance and coverage features, origin diversity, component scores, conflict state, and timestamp.
- `ContradictionAssessment` and `EvidenceUncertaintyAssessment`: separate typed assessments with their own evidence references and explanations. Uncertainty is not counted as contradiction.
- `VerificationMethodMetadata`: stable verifier name/version, optional model name/version, configuration version/digest, and whether any returned score is calibrated. The deterministic baseline emits no probability and declares its classifications heuristic.
- `VerificationBatchRequest` and `VerificationBatchResult`: a bounded list of independent evidence or relation requests, a batch ID, per-item outcomes, and per-item failures. One failure does not erase successful sibling results.

Missing source text is represented as unavailable, not an empty string. Exact source text is persisted only when canonical source resolution succeeded. Each verification attempt receives a new run ID; result IDs are deterministic within that run from the run and canonical evidence identity. A client idempotency key, when supplied, is bound to a canonical request digest so a retry can return the same run and a conflicting payload cannot reuse the key. Re-evaluation under a different verifier or configuration creates a new immutable run.

## Verification methods and classifications

The method boundary is a typed synchronous verifier protocol with bounded execution and explicit metadata. The initial core method is a deterministic lexical and structural baseline with no model download, paid API, or optional dependency. Optional NLI and LLM adapters are not part of this phase's default runtime.

The baseline compares the assertion's subject and object canonical names/aliases, predicate cue, and qualifiers against the exact original source span. It checks entity boundaries, direction, explicit local negation, and supported polarity. It returns `SUPPORTED` only for an explicit direct cue that matches the requested relation and direction. Explicit negation opposing the asserted polarity is `CONTRADICTED`. Entity co-occurrence without a relation cue is `INSUFFICIENT`. Missing or incomplete text is `SOURCE_UNAVAILABLE`. Scope, direction, alias, temporal, or linguistic ambiguity is `UNCERTAIN`. The baseline does not infer general entailment, factual truth, or indirect support. Where it cannot resolve voice/direction or a qualifier conservatively, it abstains as uncertain rather than forcing a positive or negative label.

The classifier vocabulary is `SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT`, `UNCERTAIN`, and `SOURCE_UNAVAILABLE`. A passage-level `support_kind` distinguishes direct support, direct contradiction, co-occurrence, missing relation cue, ambiguity, and unavailable provenance. The baseline's optional numeric score is null; if a future method emits a score, the result records whether it is calibrated and against which target and dataset. A normalized model score alone is never described as a probability.

## Relation aggregation and evidence assessment

Verify every graph evidence row independently. Persist those outcomes before computing the aggregate. Never overwrite or collapse individual evidence results. Preserve support and contradiction simultaneously, retain every source pointer, and do not use majority voting to erase minority evidence. A material supported/contradicted pair yields aggregate `MIXED` and an explicit contradiction assessment, unless a separately versioned scope adjudication resolves the difference. No such scope adjudicator is implemented in the baseline.

For a relation run, let `N` be the count of evidence references, `R` the count with valid canonical provenance (including a valid but withdrawn historical source), and `A` the count of active, resolved references submitted to the verifier. Let `S`, `C`, `I`, and `U` be active resolved counts classified supported, contradicted, insufficient, and uncertain. Let `X` be active unresolved/unavailable references, including withdrawn references for active assessment. Let `G` be the set of distinct non-null `source_group` values among active resolved references. The assessment exposes counts and uses these deterministic features:

```text
provenance_validity = R / N                         (null when N = 0)
evidence_coverage = A / N                           (null when N = 0)
support_score = S / A                               (null when A = 0)
contradiction_score = C / A                         (null when A = 0)
uncertainty_score = U / A                           (null when A = 0)
evidence_diversity = |G| / A                        (null when A = 0)
```

`evidence_diversity` is the fraction of active resolved passages whose source group is distinct; the implementation exposes `distinct_source_group_count` and `active_evidence_count` as its numerator and denominator. If all valid evidence is withdrawn, active coverage and support/contradiction/uncertainty scores are null, not fabricated zeros. `INSUFFICIENT` remains a separate count and is not relabeled as uncertainty. Scores are evidence composition ratios, not calibrated probabilities or truth estimates. Any available verifier confidence is exposed separately and aggregated only with a documented rule.

Aggregate classification is `SOURCE_UNAVAILABLE` when no active canonical evidence remains; `MIXED` when both supported and contradictory active evidence exist; `SUPPORTED` when at least one active passage supports and none contradict; `CONTRADICTED` when at least one active passage contradicts and none supports; `INSUFFICIENT` when active evidence exists but all results are insufficient; otherwise `UNCERTAIN`. Contradiction and uncertainty assessments retain the exact individual verification IDs and source references. Repeated text or multiple rows from one source group do not increase origin diversity.

## Persistence and reproducibility

Alembic revisions `0003` and `0004` add PostgreSQL tables for verification runs, individual evidence results, aggregate relation assessments, and append-only run events, plus stored surrounding context. Tables reference existing graph assertion/evidence and canonical snapshot/document/chunk identities with foreign keys. They do not introduce a canonical source-span table or duplicate canonical document records. PostgreSQL remains authoritative; Neo4j receives no verification projection in this phase.

Runs record scope, assertion/snapshot, request digest and optional idempotency key, verifier and optional model identity/version, complete versioned configuration and digest, status, start/completion timestamps, and bounded structured failure information. Result records retain canonical tuple and span alias, normalized and original offsets, exact original text only when resolved, classification, support kind, optional score and calibration metadata, latency, and method metadata. Relation assessment rows retain their component counts/features and references to the run. Run events record accepted, started, completed, partial, failed, and retry-related transitions. Results and completed assessments are immutable; retry means creating a new run, not mutating an earlier verification judgment. A deterministic local timeout/failure is stored as a retryable failed result with no support score.

## API and operational behavior

The versioned router follows existing FastAPI dependency wiring and generic error response conventions:

- `POST /api/v1/verification/evidence`
- `POST /api/v1/verification/relations/{relation_id}`
- `POST /api/v1/verification/batch`
- `GET /api/v1/verification/{verification_id}`
- `GET /api/v1/verification/relations/{relation_id}`
- `GET /api/v1/verification/health`
- `GET /api/v1/verification/config`

History reads are paginated and capped by configuration. Batch size and verifier execution time are bounded. Relation verification reads at most `max_relation_evidence + 1` rows (default cap 1,000, hard maximum 10,000) and rejects an over-limit assertion before creating a run; it never silently returns a partial aggregate. A synchronous custom verifier that ignores cancellation can continue in its bounded worker after the API timeout. PostgreSQL is required for verification; Neo4j is not. Missing assertion/evidence returns 404, invalid tuple or mismatched evidence returns a typed 422/409 error, unavailable PostgreSQL returns generic 503, and a verifier timeout returns a recorded retryable result rather than a fabricated label. Health/config responses disclose the configured method and version but never credentials or connection strings.

## Evaluation protocol and annotation

The evaluation harness is independent of retrieval and adaptive control. Manually labeled JSONL examples include a stable example ID; assertion and snapshot IDs; canonical source tuple and alias; normalized and original offsets; exact source text or its digest; subject, predicate, object, qualifiers; gold support class; optional direct/indirect/co-occurrence label; annotator and adjudication metadata; and source-group ID. Labels are `SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT`, and `UNCERTAIN`; source validity is separately labeled. Unavailable sources are measured in the resolver track rather than treated as relation-classifier negatives.

Report confusion matrix, accuracy, per-class precision/recall/F1, macro-F1, contradiction precision/recall, uncertainty precision/recall, source-span validity rate, verifier latency, and measurable cost. Calibration metrics (Brier score, ECE, reliability bins) are emitted only when a verifier supplies a score and labels define its probability target; the deterministic baseline does not, so those metrics are explicitly unavailable for it. Cost remains null unless a measured local resource rate or provider price is supplied. Group train/development/test splits by source group and snapshot to prevent near-duplicate leakage. Keep source-resolution correctness, individual relation classification, and aggregate assessment evaluation as separate tracks.

MuSiQue, 2WikiMultiHopQA, and HotpotQA do not automatically provide exact graph assertion-to-span support, contradiction, uncertainty, or withdrawn-source labels. Evaluation requires additional relation and evidence-span annotation, including relation direction, polarity, time/scope, co-occurrence-only negatives, and adjudicated disagreements. No synthetic benchmark result will be reported as an empirical finding. Existing Phase 1 hypotheses remain unchanged; the Phase 6 implementation tests only contracts, determinism, and reproducibility, not the research effect.

## Failure handling, limitations, and scope boundary

Missing, stale, cross-snapshot, cross-document, out-of-bounds, text-mismatched, unpublished, or withdrawn evidence never receives positive support. One malformed evidence reference does not remove other passage results. A verifier exception or timeout records a failed/uncertain outcome with error type and retryable state, without exposing exception details or credentials. Historical withdrawn text remains auditable but never contributes to the active aggregate.

Known baseline limits include exact alias/cue matching, weak paraphrase recall, incomplete passive-voice and temporal reasoning, heuristic negation scope, and lack of calibrated confidence. The deterministic verifier is a reproducible filter for explicit lexical evidence, not an entailment model or fact checker. No adaptive controller, reinforcement learning, contextual bandit, retrieval stopping, graph expansion policy, answer generation, or AGRA decision logic is introduced.

## Implementation and validation sequence

1. Add this reviewed design and the typed verification contracts.
2. Implement and unit-test canonical original-span resolution and its structured errors.
3. Implement and unit-test the verifier protocol and deterministic baseline.
4. Implement and test independent passage verification and deterministic aggregate assessments.
5. Add the additive migration, persistence store, and audit-event behavior; run PostgreSQL integration checks where the local services permit.
6. Add bounded API routes, structured logging, and OpenAPI contract tests.
7. Add manually labeled evaluation format, utility metrics, example config, and documentation.
8. Run the backend unit/integration suites, Ruff, mypy, migration checks, and available Docker-backed tests; record actual outcomes in `phase_6_validation.md`.

No Phase 1–5 research content or canonical source contract is changed. Phase 7 requires explicit human approval.
