# MuSiQue Annotation Guidelines v2

**Guideline ID:** `musique-annotation-guidelines-v2`  
**Status:** FORMALLY APPROVED — EFFECTIVE 2026-12-07; not frozen  
**Dataset:** `musique-ans`, version `v1.0`  
**Scope:** Human annotation of the 20-question MuSiQue smoke cohort

> This is the prospectively effective v2 release. It does not change or reinterpret historical Reviewer A, Reviewer B, or adjudicator records, frozen snapshots, or SHA-256 inventories. Do not claim that earlier reviews followed v2.

The owner-approved prospective scope (Gate 1 Decision 2A; approval date not recorded) covers this guideline's complete text, including Appendices A and B, for the 20-question `smoke_20` cohort from `musique-ans` v1.0. The owner formally approved this exact release on 2026-12-06, effective prospectively on 2026-12-07. It prohibits retrospective reclassification of historical submissions and records. Prospective supersession of `musique_annotation_protocol.md` begins on 2026-12-07; that older protocol remains unchanged.

## 1. Purpose and integrity rules

Annotate only what the visible source text supports. Keep each reviewer's work independent until both submissions are frozen for comparison. Preserve uncertainty, contradiction, and unsupported evidence as such; do not resolve ambiguity by guessing.

MuSiQue answers, decomposition, supporting-fact flags, and other evaluation labels are not evidence and must not be exposed in reviewer views or copied into annotation records, retrieval payloads, or graph payloads. Dataset support flags are evaluation references only. They do not establish verified evidence, graph facts, or a query plan.

Every annotation must retain its author, immutable annotation UUID, question and paragraph identity, timestamps, and the paragraph provenance hashes required by the existing local schema. Do not normalize, reconstruct, truncate, or silently repair source text or offsets.

## 2. Paragraph screening and contradictions

The existing `paragraph_review` schema supports exactly these outcomes:

- `candidates_recorded`: one or more candidate evidence spans were recorded for this paragraph.
- `no_candidate`: the reviewer found no candidate evidence for the question in this paragraph.
- `uncertain`: the reviewer cannot make a reliable screening decision.

Do not add a contradiction screening outcome. When text supports a proposition that conflicts with another proposition, record the relevant exact excerpt(s) as `span` records using the existing classification values (`SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT`, `UNCERTAIN`, or `SOURCE_UNAVAILABLE`). Link the competing annotation record IDs and explain the issue in a `disagreement` record when a disagreement between reviewers or records needs tracking. A contradiction is an evidence judgment, not a fourth screening result.

## 3. Evidence spans and provenance

The existing span/excerpt contract uses `start`, `end`, and `quote`; it has no excerpt SHA-256 field. Offsets are half-open Unicode code-point offsets into the exact original paragraph text. The quoted text must equal the original paragraph slice `text[start:end]` exactly. Preserve line endings and Unicode composition.

The paragraph task's provenance fields are `source_sha256` and `paragraph_sha256`. Validate both against the immutable task/source material; do not add an unsupported excerpt-hash requirement. For a source-backed span, the exact excerpt is required and its paragraph identity, paragraph hashes, offsets, and slice must validate. The existing schema permits an absent excerpt only for `SOURCE_UNAVAILABLE`; that record is not qualifying evidence and cannot support a relation or approved plan. Entity `mention` values use the same half-open code-point offsets and exact-slice check as span excerpts.

Use a stable `claim_key` agreed by the reviewers for propositions intended to be compared. Do not change a claim key after seeing the other reviewer's decisions simply to make records appear to match. Record uncertainty or contradictory excerpts without discarding either relevant source passage.

## 4. Plans and reasoning hops

Create a plan from the question and the evidence independently identified by the reviewer. The local `Plan` record inherits the common annotation metadata and has `paths` and `uncertainty`. Each path is a nonempty list of `Hop` records with `step`, `entities`, `required_relations`, `evidence_requirements`, `candidate_paragraph_ids`, and `span_ids`. These fields store names and references; the schema does not designate intermediate entities, define `plan_source` or hop qualifiers, or validate semantic hop ordering. For an approved plan, workspace validation requires each hop to reference valid approved `SUPPORTED` spans among its candidate paragraphs.

The current question view does not expose decomposition subquestions. Reviewers therefore cannot claim that the CLI showed them decomposition-assisted prompts. Do not retrospectively infer or document what an earlier reviewer saw. Use only the materials actually provided in that reviewer's workspace.

Plans must not be reverse-engineered from MuSiQue support labels. Accepted plan hops require approved `SUPPORTED` span references under the existing local validation contract. A valid local plan is still subject to separate Phase 7 structural validation before it can be represented as an AGRA query plan.

## 5. Independent blind graph review and coordinator binding

Graph annotation is paragraph-based and blind to answers and support labels. Each graph reviewer independently receives `blind_context.json` and the applicable instructions, works in a separate controlled working copy, and records paragraph-grounded entity and relation draft decisions there. Preserve exact paragraph text, provenance, the reviewer's authorship, and dependent relation UUID references. Do not share one reviewer's draft with the other before both independent submissions are frozen.

The current CLI does **not** support saving paragraph-only graph annotations: its local annotation records require a valid `question_id` and a valid question–paragraph pairing. Therefore, do not describe the CLI as a paragraph-only draft collector. The coordinator collects reviewer drafts and coordinates reconciliation while preserving reviewer isolation; this does not grant access to either live reviewer workspace or its contents. Each reviewer attests to the completeness of their own submission. After the required reviewer attestations, a separate freeze operator creates each frozen snapshot and inventory; the coordinator does not replace the freeze operator or independently perform the freeze operation. An independent verifier verifies both freezes. The adjudicator may access both frozen packages and comparison materials only after both freezes have been independently verified. Coordinator access to pseudonymous frozen materials and the crosswalk remains post-freeze and limited to reconciliation. The coordinator then binds each accepted draft record to one or more valid `(question_id, paragraph_id)` occurrences in a separate, controlled step, without changing the substantive decision or its author/provenance. Each bound ledger record must satisfy the existing schema and pairing checks. Preserve the source draft UUID and each resulting bound-record UUID in a coordinator-maintained crosswalk, because the current schema has no dedicated source-working-draft link field. Keep the original drafts and crosswalk with the audit materials; do not expose answers or support labels during binding.

If a relation references entity records, preserve those dependent UUID references consistently through binding. Do not infer a graph relation from a dataset label, paragraph co-occurrence, or title similarity. Only evidence-backed decisions belong in the human annotation ledger.

## 6. Validation boundaries

The `musique_annotations.py validate` command performs local annotation-workspace validation. Depending on options, it checks local schemas, IDs, whether declared reviewer IDs are registered, whether a record author is excluded from that record's reviewer IDs (self-review prevention), question/paragraph membership, provenance hashes, exact excerpt slices, cross-record references, and required local coverage. These reviewer checks are record-metadata-level checks of declared pseudonymous IDs only. They do not verify real-world human identities, establish that different IDs represent different people, authenticate reviewers, or enforce filesystem/workspace isolation. The approved reviewer-independence policy remains in force, but its human identity and access-control requirements are not established by these code or validator checks. Actual identity verification and workspace separation require their separately approved and operationally verified governance and access controls; those controls have not been established here. The command does not perform Phase 7 AGRA validation.

Phase 7 validation is a separate structural check using the Phase 7 contracts:

```python
AGRAQueryPlan.model_validate(plan_payload)
AGRAExecutionRequest.model_validate(request_payload)
```

These calls check the corresponding Phase 7 model structures; they do not replace local annotation validation, semantic human review, canonical provenance binding, or Phase 8 answer-release checks. Do not claim that a successful local validator run validates an AGRA query plan or execution request.

## 7. Entities, relations, predicates, and source groups

Use entity and relation records only when the cited source span supports the mention or directed relation. Preserve entity identity, aliases, qualifiers, uncertainty, conflict notes, and exact mention spans according to the existing record contracts. Preserve relation-to-entity and relation-to-span UUID references. For an approved relation, each referenced span must be an approved `SUPPORTED` span for the same question and paragraph; both endpoint entity records must also be valid for that question and paragraph. Do not treat `SOURCE_UNAVAILABLE`, a dataset support label, or a merely plausible quote as evidence qualification.

The owner approved the 15-predicate smoke-pilot vocabulary in Appendix A on 2026-12-02. This approval is prospective and does not formally approve or freeze the complete guideline. The vocabulary is not enforced by code or automatic extraction rules. Do not silently rewrite historical predicates or claim historical records used this vocabulary.

The importer uses source-group policy `musique-unknown-origin-v1`: it assigns one stable source-group UUID to all documents in a cohort because their source origins have not been established by reviewed evidence. Titles do not establish independent origins. A normalized title key is retained for audit only and does not alter source-group assignment. Any future reclassification requires a separately approved importer-policy change; the current importer has no per-document override.

## 8. Reviewer independence, review, and adjudication

Reviewer A (`reviewer-a`) and Reviewer B (`reviewer-b`) must work in separate workspaces and must not inspect or discuss each other's annotations before both submissions are frozen. These are approved role pseudonyms, not appointments or authenticated identities. Each reviewer attests to the completeness of their own submission and closes it before the freeze operation. The coordinator collects reviewer drafts and coordinates reconciliation, but has no access to either live reviewer workspace or its contents and does not replace the separate freeze operator or independently perform the freeze. After the required reviewer attestations, the separate freeze operator creates each submission's snapshot and inventory; the CLI does not provide a freeze or export command. An independent verifier verifies both freezes. The adjudicator (`adjudicator-1`) is a separate person and may access both frozen packages and comparison materials only after both freezes have been independently verified. The neutral coordinator must not be either reviewer or the adjudicator. Retain each original submission and its metadata. Coordinator access to pseudonymous frozen materials and the crosswalk remains post-freeze and limited to reconciliation. The independent verifier has read-only access limited to relevant evidence and test objects and provides a dated report with findings, evidence references, scope, and limitations. `merge` creates a separate combined workspace but does not freeze or hash its inputs and does not enforce either access gate. Keep frozen snapshots and inventories unchanged.

On 2026-12-04 the owner approved the freeze/access policy directions and independent-verification scope/report requirements. The owner separately approved in principle the specified security-role separations, owner closure-authority role, and proposed sign-off sequence. Decision 3D (approved in principle; approval date not recorded) clarifies the role-separation boundaries: the identity custodian is separate from the coordinator, administrator, and backup roles; the independent verifier is separate from configurators, with only the narrowly defined archive-operator function identified as an exception; and the archive administrator is separate from ordinary Windows administrators and annotation roles. Decision 3E (approved; approval date not recorded) preserves the earlier requirement that archive operation and independent verification be performed by different people: the archive operator may perform only the narrowly defined archive-operation duties, the verifier must not perform those duties, and the verifier remains separate from all other configurators. Decision 3D's exception does not permit the verifier to perform archive operations or weaken verifier separation; it creates no additional archive-operator permissions. These are policy decisions only and remain subject to feasibility assessment and independent verification. Those decisions did not themselves formally approve this complete guideline, set its effective date, appoint roles, provision access, configure controls, or authorize an operational freeze, adjudication, reconciliation, or closure. A comparison workspace or merged material must not be made available to the adjudicator before both freezes are independently verified. The CLI does not authenticate users or enforce filesystem access. No prospective roles are appointed; Windows access controls are not configured or verified; and archive destination selection remains deferred. Do not treat separate directory names or pseudonym registration as effective isolation. Formal approval and effectiveness are recorded above; prospective annotation remains separately gated under Decision 1 and the readiness checklist, including preregistration, role appointments, verified access controls, retention/withdrawal procedures, coverage and reconciliation artifacts, and required safeguards. Freeze authorization remains a distinct later gate.

After independent submissions are frozen, the adjudicator compares the records, retains both relevant evidence passages where warranted, and records disagreement-resolution outcomes with the competing record IDs, resolution rationale, and retained IDs. Adjudication resolves disagreements; it does not grant final approval to an individual annotation record. Under Decision 4A (approved in principle; approval date not recorded), the research owner holds formal approval authority for individual records and final authority to accept the completed annotation package after adjudication. Decision 4B (approved; approval date not recorded) keeps annotation `Record.status` separate from supplemental-register statuses: `Record.status` remains `draft`, `approved`, or `rejected`; `approved` means formal research-owner approval; register `covered` means the coverage unit is completed; and register states including `pending` and `unresolved` are not interchangeable with record statuses. Do not infer a mapping between these systems. Preserve the original reviewer records. A revised substantive decision receives a new annotation UUID; do not overwrite the earlier decision. The approved policy requires a linked revision containing a revision reference, reason, author, and timestamp; post-freeze revisions require research-owner authorization. The existing schema has no dedicated revision-reference field, so the relationship must not be assumed to be represented until an approved implementation mapping exists. The CLI's review action updates a draft record's `status` and `reviews` in place; it supports the three schema statuses and review decisions `accept`, `revise`, and `reject`, but does not enforce owner-only use of `approved`. A reviewer status update or adjudicator resolution must not be treated as the research owner's formal record approval. The CLI does not define an `in_review`, `pending`, or `unresolved` value for `Record.status`, nor a complete append-only event history. Snapshot and preserve revisions at the approved milestones.

The `Disagreement` schema contains `record_ids`, `resolution`, and `retained_ids`; an approved disagreement must be authored by an adjudicator, and retained/rejected target statuses must agree with that adjudication. The schema has no explicit unresolved-disagreement field and does not itself tie each disagreement to a reconciliation unit, claim key, source-span provenance, and final adjudication record. Under Decision 4A (approved in principle; approval date not recorded), when adjudication cannot defensibly resolve a disagreement, preserve its supplemental-register entry as `unresolved`, retain both reviewers' positions and evidence, and do not force agreement or silently mark a record accepted. Require an explicit research-owner decision before accepting a package containing an unresolved disagreement. Decision 4C (approved; approval date not recorded) clarifies that Decision 4A's initial `pending` status and unresolved-disagreement `unresolved` status refer exclusively to supplemental-register entries. This is a documentation-only clarification and authorizes no annotation, collection, ingestion, experiments, freeze, package acceptance, Phase 9.8 closure, or Phase 10. Under Decision 4B (approved; approval date not recorded), annotation `Record.status` remains `draft`, `approved`, or `rejected`, with `approved` reserved for formal research-owner approval; supplemental-register states remain separate, with `covered` meaning a completed coverage unit and `pending`/`unresolved` retaining their register meanings. These status systems are not interchangeable, and no mapping is authorized. The owner approved in principle a supplemental reconciliation register on 2026-12-03 and approved its detailed Group 1 data contract on 2026-12-03. The fields and states in `phase_9_8_readiness_specifications.md` §§1.2.1–1.2.2 are supplemental register fields, not annotation-schema fields; the register workflow is not implemented or operationally authorized. Do not claim reconciliation is complete until its operations are implemented and verified.

The owner approved a partial Group 2 policy on 2026-12-04: individual-record withdrawal and participant withdrawal are separate and use the proposed reconciliation-register links; frozen reviewer snapshots and packages remain unchanged; future-analysis-only handling is the default; and withdrawn records are excluded from future analyses in principle. Decision 3B separately governs any required coverage unit marked `excluded`: it remains in the original denominator, does not count as covered, and prevents the 100% coverage gate from passing. How a withdrawn record is represented in coverage and the resulting downstream analysis-output effects remain unresolved; do not infer a withdrawal-specific status or change an expected set. Under Decision 3C (approved; approval date not recorded), deferred Group 2 retention and deletion decisions apply specifically to Group 2 annotation and reconciliation records; candidate-information retention and deletion remain governed separately by the approved B3 decisions. For Group 2 annotation and reconciliation records, retention periods, deletion schedules, audit-history retention or preservation policy, backup-expiry rules, and operational retention or deletion procedures remain unresolved. Operational use and external custody/storage/access/retention/deletion controls for `withdrawal_case_ref`, and role appointments, operational responsibilities, and sign-off authority are also explicitly deferred. These decisions do not authorize withdrawal-case creation or processing or information collection. No record is approved automatically.

The owner approved the prospective agreement methodology and integrity gates in Appendix B on 2026-12-02. The local validator still does not calculate agreement. Do not report scores from the validator or claim consensus from structural validation. Reviewer A/B submissions created before that methodology was finalized are historical; any analysis of them is exploratory and retrospective, not preregistered agreement. Do not rewrite their records or metadata.

## 9. Completion requirements and coverage verification

The coverage gates apply to each independent reviewer. The smoke cohort has **391 prepared paragraph IDs** and **400 distinct question–paragraph pairs**. These are different coverage units and must be reported separately:

1. **Prepared paragraph-ID screening coverage: 391/391 per reviewer.** Verify that every immutable `paragraph_id` in `paragraph_tasks.json` has the required final paragraph-review coverage in that reviewer's ledger. The local workspace validator's paragraph coverage is keyed to these task IDs; inspect its report and reconcile covered IDs against the task manifest. Repeated appearances of the same ID do not increase this count.
2. **Question–paragraph pair coverage: 400/400 per reviewer.** Verify every distinct `(question_id, paragraph_id)` pair in the question/candidate occurrence manifest against its question-bound paragraph-review record and, for graph drafts, the bound records or coordinator crosswalk. Count distinct pairs, not annotation rows: duplicate rows for one pair do not add coverage, while the same paragraph ID paired with different questions counts as separate pairs. The current CLI's paragraph progress and local completion check do not establish this separate 400-pair measure; the coordinator must produce and inspect an occurrence reconciliation from the manifests and bound-record/crosswalk data. A single paragraph-ID record may contribute to the 391-ID set but does not certify coverage of every occurrence of that paragraph.
3. **Question-plan coverage: 20/20 per reviewer.** Each reviewer must submit a plan for each question as an independent agreement input. After adjudication, retain one approved plan per question with accepted alternatives represented in its paths.

Every accepted evidence span must pass exact source validation (100%): source identity and paragraph hashes must match, offsets must be within the original text, and `quote` must equal the exact source slice. Resolve or explicitly retain disagreements, and inspect validator findings manually. A complete validator report is a structural/workflow result, not proof that annotations are semantically correct or that reviewers agree. The 20-question smoke cohort is a workflow pilot, not a statistically conclusive benchmark.

Do not begin E6/E7 based only on annotation completion. Canonical source-span mapping, Phase 6 verification, Phase 7 structural validation, pair matching, and the frozen experiment protocol remain separate prerequisites. Do not change Phase 8 answer-release gates.

## Appendix A — Prospective predicate vocabulary and temporal modeling

**Predicate roster owner-approved 2026-12-02 for prospective smoke-pilot use; complete guideline formally approved 2026-12-06 and effective 2026-12-07, but not frozen.** The roster is not enforced in code. Predicates are directed from semantic subject to semantic object and require explicit supporting evidence. Do not infer relations from co-occurrence or rewrite historical predicates.

### Temporal modeling

Use the existing relation `qualifiers` map by default for dates and time information attached to a fact. Create a date entity only when that date is independently meaningful for graph queries. Do not create a date-only graph edge merely to store a date. If a date cannot qualify an existing fact and is not independently queryable, retain it in annotation evidence pending an approved representation.

`born_on` and `founded_in` are owner-approved conditional predicates. Use a date entity with either predicate only when the date is independently meaningful for graph queries; otherwise represent the temporal value as a qualifier on an applicable birth or founding fact.

### Qualifier conventions

The temporal and qualifier convention exactly as written in this Appendix A is owner-approved for prospective use (Gate 1 Decision 2B; approval date not recorded). This is an annotation-policy decision only; it does not imply enforcement by local schemas, validators, or extraction rules.

| Key | Allowed value | Example | Use |
|---|---|---|---|
| `time` | One temporal value, as a string, in one of these formats: `YYYY`, `YYYY-MM`, `YYYY-MM-DD`, or an ISO 8601 datetime with an explicit UTC offset. | `{"time": "1843"}`; `{"time": "1843-06-15T10:30:00+00:00"}` | A single time or date attached to a fact. |
| `time_start` | An inclusive interval start in any allowed `time` format. | `{"time_start": "2001"}` | The earliest included point of a stated interval. |
| `time_end` | An inclusive interval end in any allowed `time` format. | `{"time_end": "2004"}` | The latest included point of a stated interval. |
| `role` | A concise string grounded in the source wording. | `{"role": "team manager"}` | A stated role; do not infer employment or seniority. |
| `degree` | The explicitly stated degree name as a string. | `{"degree": "Bachelor of Science"}` | A degree supported by the source; do not infer one from attendance or study. |
| `scope` | A concise, source-grounded phrase delimiting where or to what the assertion applies. | `{"scope": "in Scotland"}` | Clarifies an assertion's explicit scope; it does not replace a place, entity, or relation. |
| `polarity` | Exactly `positive` or `negative`. | `{"polarity": "negative"}` | Records the proposition's stated polarity, not uncertainty or reviewer disagreement. |

Preserve the source's temporal precision. For example, if the source states only a year, record `"1843"`; do not add a month, day, time, or timezone. Use `time_start` and `time_end` for explicitly stated intervals, with both bounds inclusive. For an open interval, record only the bound supported by the source; omit the other key. Do not use an empty string, `null`, or an invented endpoint. When both bounds are present, the end must not precede the start where their precision permits comparison.

For an explicitly time-bounded `member_of` claim, use these interval qualifiers. Record non-contiguous membership periods as separate claims; do not collapse them into a single continuous interval.

Qualifier matching is exact by key and value. The prospective key `time` is not interchangeable with `year`: for example, `{"time": "1843"}` does not match `{"year": "1843"}`. Preserve historical `year` values as recorded. Do not silently migrate or rewrite historical annotations, plans, or snapshots.

### Core and conditional predicates

| Predicate | Definition and direction | Qualifier guidance |
|---|---|---|
| `born_in` | Person → birthplace. | A stated birth date may be a temporal qualifier on this birth fact. |
| `located_in` | Placeable entity, facility, or organization → geographic or administrative location. | Add time or scope only when explicitly stated and relevant. |
| `part_of` | Structural, compositional, or conceptual component → containing whole. Do not use for membership in an organization. | Add scope only when needed to clarify the inclusion. |
| `member_of` | Person, team, or group → organization, association, or league, when membership is explicit. | Record explicitly time-bounded membership with temporal qualifiers. Do not use venue or competition participation as a substitute for membership. |
| `founded_by` | Organization or institution → founder person or group. | A stated founding date may qualify the founding fact. Founding-place information remains in source evidence until an accurate representation is separately approved; `scope` must not be used as a substitute. No new predicate is approved. |
| `authored_by` | Written or composed work → author person or group. Use for authorship of the work's content. | Distinguish authorship from editing, direction, performance, and publication. |
| `created_by` | Artifact, character, product, or production → explicitly named creator, where a more specific role such as authorship does not apply. | Preserve stated collaborator and production-role distinctions. |
| `employed_by` | Person → employer, only when employment is explicit. | Preserve explicit time limits; do not infer employment from a role or title alone. |
| `educated_at` | Person → educational institution, when attendance or study is explicit. | A stated degree or completion date may be a temporal or degree qualifier. |
| `born_on` *(conditional)* | Person → birth date, only when that date is independently meaningful for graph queries. | Otherwise attach the date as a qualifier to an applicable birth fact. |
| `founded_in` *(conditional)* | Organization → founding date, only when that date is independently meaningful for graph queries. | Otherwise attach the date as a qualifier to an applicable founding fact. |

Keep `part_of` distinct from `member_of`: structural or conceptual inclusion is not organizational membership. A venue relation or participation in a competition must not be silently mapped to either predicate; use a separately approved venue or competition predicate when supported.

Keep `authored_by` distinct from `created_by`: authorship identifies the work's author, while creation applies to an explicitly created item or production when authorship is not the more precise role. Both claims may be recorded for the same item only when each is independently supported by explicit evidence; do not infer one from the other.

**Owner-approved policy direction — 2026-12-03:** Founding-place information remains in source evidence until an accurate representation is separately approved. `scope` is not a substitute, and this decision approves no new predicate. The specific representation remains outside this guideline's controlled vocabulary pending a separate approval.

### Optional pilot candidates

The following four predicates are owner-approved as optional, evidence-triggered predicates for the 20-question pilot. They are not mandatory for any question, are not enabled as automatic extraction rules, and may be used only when explicit source evidence supports the relation.

| Candidate predicate | Proposed meaning and direction |
|---|---|
| `operated_by` | Vessel, facility, or system → operating organization. |
| `competes_in` | Team → competition, league, or division; keep it distinct from membership and use temporal qualifiers for stated seasons. |
| `home_venue` | Team → venue; keep it distinct from membership and part–whole relations. |
| `received_award` | Person or work → award; an explicitly stated category may be a qualifier, and an award year uses the prospective `time` key. |

Venue and competition statements must not be mapped to `member_of` or `part_of`. Use `home_venue` or `competes_in` only when the source explicitly supports that distinct relation. Do not force a source statement into a predicate when that changes its meaning. Preserve uncertainty and qualifiers using the existing annotation fields. Owner approval of this roster does not configure automated extraction or establish any relation as fact.

### Deferred and rejected predicates

The following predicates are deferred and remain outside the 20-question smoke-pilot vocabulary: `cousin_of`, `launched_by`, `holds_role_at`, `named_after`, and `influenced_by`.

The owner rejected `related_to` and `date_of` on 2026-12-02. Do not use them as controlled predicates in prospective v2 annotation.

### Compatibility with current graph conventions

The local annotation and Phase 5 graph schemas accept predicate strings and string-valued qualifier maps but do not enforce this proposed vocabulary or the qualifier formats, polarity values, interval semantics, or predicate-specific qualifier rules. Existing tests use both `year` and `time`; Phase 7 assessment compares requested qualifier keys and values exactly, so a `time` requirement will not match an assertion containing only `year`. The evidence verifier recognizes some temporal keys but does not implement the proposed inclusive `time_start`/`time_end` interval semantics. Preserve historical values without migration. Any future schema, validator, assessment, verifier, or extraction changes require separate implementation and validation; this guideline update does not make those changes. Graph relations require subject and object entity IDs. Automated extraction requires separately configured explicit patterns matching both entity mentions in the same sentence; approving this vocabulary does not add extraction rules.

## Appendix B — Prospective agreement methodology

**Owner decision recorded 2026-12-02:** The matching rules, aggregation policy, and integrity gates below are approved for prospective v2 annotation. This decision approves the methodology only; it does not formally approve or freeze this guideline, set its effective date, or authorize v2 annotation before formal release.

### Historical and prospective use

Reviewer A/B records created before this methodology was finalized were not collected under this preregistration. Any comparison of those records is exploratory and retrospective. Do not describe it as preregistered agreement, use it to claim prospective v2 compliance, or rewrite historical annotations, reviewer metadata, snapshots, or inventories.

Apply this methodology prospectively only after the guideline and preregistration are formally approved and frozen. Select one reviewer-designated final submission per task before comparison. Preserve superseded drafts and revision history; do not select or alter a scored version after seeing the other reviewer's decisions.

### Matching rules and measures

1. **Paragraph screening.** Match decisions by `(question_id, paragraph_id)` and compare the existing outcomes exactly: `candidates_recorded`, `no_candidate`, and `uncertain`. For the 400 occurrence units, report raw agreement, Cohen's kappa, and the confusion matrix. Missing or unmatched decisions are coverage failures; do not impute an outcome.
2. **Entity mentions and identity.** The primary entity-mention match requires identical half-open Unicode code-point boundaries `(start, end)` and matching `entity_type`. Use one-to-one matching and report precision, recall, and F1. Report overlap-based matching separately as a diagnostic, not as the primary score. Assess entity identity through a preregistered crosswalk; never align reviewer-specific UUIDs as identity. Use the 391 unique paragraph IDs as the graph-annotation coverage units, deduplicating bound occurrences through the coordinator crosswalk.
3. **Relations and qualifiers.** After entity alignment, match exact directed `(subject, predicate, object)` triples, preserving direction and the predicate-vocabulary version frozen for prospective comparison. Report precision, recall, and F1 for triples. Compare qualifier maps separately using exact keys and values, and report triple-plus-qualifier matching separately. Do not normalize `year` into `time` or otherwise migrate historical qualifier keys.
4. **Question plans.** Keep plan agreement separate from entity, relation, and evidence-span agreement. Match plans by question using frozen alignment rules for entities, predicates, and evidence obligations. Preserve hop order within each path and treat alternative paths as unordered. Report plan coverage, exact question-level path/hop agreement, and obligation overlap separately. The denominator is the 20 questions per reviewer.
5. **Evidence spans.** Use stable, preregistered `claim_key` values. An exact match requires identical `start`, `end`, and `quote`; report precision, recall, and F1 for exact span matches. Report classification agreement separately. For graph-level spans, use the 391 unique paragraph IDs after deduplication through the coordinator crosswalk; for question-specific claims, retain the `(question_id, paragraph_id, claim_key)` unit.

For set-based entity, relation, and span measures, use one-to-one matches. Report unmatched items and tasks with no annotations separately; do not let both-empty tasks inflate F1. Treat `uncertain` as an explicit screening outcome. Report uncertain evidence, missing records, and source-unavailable spans separately rather than converting them into negative judgments.

### Aggregation, adjudication, and quality gates

The 20-question smoke pilot uses **descriptive-only agreement reporting**. Report counts, denominators, raw screening agreement, Cohen's kappa, confusion matrix, and the approved precision/recall/F1 measures. Do not calculate confidence intervals or apply numerical semantic pass/fail thresholds to this pilot. The pilot is a workflow smoke test, not a statistically conclusive benchmark.

Report adjudication independently from pre-adjudication reviewer agreement. The adjudicator is not a third vote. Preserve both independent submissions, and report adjudication counts, retained/rejected records, unresolved disagreements, and rationale separately.

Require **100% coverage per reviewer** for 391 prepared paragraph IDs, 400 question–paragraph pairs, and 20 question plans. Every required unit remains in its original denominator. Marking a required unit as `excluded` records its status and reason only: it does not count as covered and does not reduce the denominator. Any excluded required unit prevents the 100% coverage gate from passing. Changing this rule requires a separate explicit owner decision. Require **100% exact source validation** for every accepted evidence span. These are integrity gates, not semantic agreement thresholds. Missing coverage or invalid source spans must be resolved; documenting an exclusion does not satisfy coverage.

### Implementation boundary

The local `musique_annotations.py validate` command checks structural, provenance, and workflow requirements; it does not calculate these agreement measures. Its `agreement` result remains unset. The approved methodology therefore requires a separately documented analysis procedure for prospective submissions. No application code, validator behavior, or historical record is changed by this guideline.

## Compatibility matrix

| Guideline requirement | Current implementation | v2 treatment |
|---|---|---|
| Screening outcomes | `candidates_recorded`, `no_candidate`, `uncertain` | Uses only these values; contradictions use existing span/disagreement records |
| Evidence provenance | `start`, `end`, `quote`; paragraph provenance hashes; exact Unicode slicing | Uses supported fields and exact-slice validation; does not require excerpt hash |
| Plan origin metadata | No `plan_source` in local Plan schema | Explicitly omitted |
| Decomposition-assisted view | Current question view does not expose decomposition subquestions | Limitation disclosed; no claim about historical reviewer views |
| Blind paragraph graph drafts | CLI records require question ID and valid question–paragraph pairing | Independent working copies first; coordinator binding afterward; no paragraph-only CLI claim |
| Phase 7 validation | Separate AGRA Pydantic contracts | Names `AGRAQueryPlan.model_validate` and `AGRAExecutionRequest.model_validate` as separate structural checks |
| Agreement | Local validator does not calculate agreement and returns no agreement result | Matching rules and integrity gates owner-approved 2026-12-02 for prospective use; historical drafts remain exploratory; smoke reporting is descriptive only |
| Predicate vocabulary and qualifiers | Local schemas accept strings and do not enforce the controlled vocabulary or qualifier convention | The 15-predicate smoke-pilot roster was owner-approved 2026-12-02 for prospective use; it is not enforced in code. The complete guideline was formally approved 2026-12-06, effective 2026-12-07, and remains unfrozen. |
| Qualifier compatibility | Tests contain both `year` and `time`; assessment matches exact keys and values; interval semantics are not implemented | Prospective `time` is distinct from historical `year`; no silent migration; technical compatibility work remains separate |
| Source groups | Existing single `unknown_origin` policy; title normalization is a key, not a group creator | Preserves current behavior |
| Historical records | Existing reviewer metadata, frozen artifacts, and inventories are immutable for this prospective draft | No retroactive v2 attribution or changes |
| Completion coverage | 391 prepared paragraph IDs; 400 distinct question–paragraph pairs | Reports both; occurrence reconciliation is a coordinator check beyond CLI progress |

## Recorded approvals and outstanding operational prerequisites

- **Recorded formal release:** Gate 1 Decisions 2A–2C remain approved as recorded. The exact release is ID `musique-annotation-guidelines-v2`, source `docs/research/musique-annotation-guidelines-v2.md`, complete text including Appendices A and B. Formal approval date: 2026-12-06. Effective date: 2026-12-07. No release number is assigned; no checksum or freeze is claimed or authorized.
- The owner approved prospective supersession of `musique_annotation_protocol.md` on 2026-12-02. Supersession begins on 2026-12-07, the effective date of this release. The older protocol remains unchanged as a historical record, and existing submissions must not be retrospectively reclassified.
- The 15-predicate smoke-pilot roster was approved separately on 2026-12-02; that decision and this formal guideline approval do not authorize freeze or operational work.
- Operationalize the approved methodology in a frozen preregistration package, including the entity crosswalk, predicate and evidence-obligation alignment rules, stable claim-key assignment, and reporting template, before prospective v2 annotation. Do not reopen the owner-approved matching rules or add smoke-pilot semantic thresholds or confidence intervals.
- The owner approved the two-reviewer, separate-adjudicator, neutral-coordinator governance structure in principle on 2026-12-02. Confirm named human appointments, actual storage platform and enforceable access controls, identity-mapping custodian, retention rules, and the approved sign-off procedure before prospective v2 annotation.
- Confirm the coordinator-owned crosswalk and occurrence-reconciliation artifact for all 391 paragraph IDs and 400 question–paragraph pairs, including its storage location and signatories.
- Group 3 policy approval on 2026-12-04 covers the freeze/access directions and proposed sign-off sequence in principle. Operational freeze authorization, role appointments, access enforcement, archive/inventory protection, retention, and execution remain pending. Formal approval and effectiveness of this guideline are separate from the later, separate authorization to freeze v2. This release is formally approved and effective, but remains unfrozen; operational prerequisites remain pending.
- The owner approved the founding-place policy direction on 2026-12-03: retain founding-place information in source evidence until an accurate representation is separately approved; do not use `scope` as a substitute, and do not infer approval of a new predicate. A future graph representation requires separate approval.
- Decision 4A (approved in principle; approval date not recorded) assigns formal individual-record approval and final post-adjudication package acceptance to the research owner; reviewers update statuses during annotation; the adjudicator records resolution outcomes only; and unresolved disagreements require an explicit owner decision before package acceptance. Decision 4C (approved; approval date not recorded) clarifies that 4A's initial `pending` status and unresolved-disagreement `unresolved` status refer exclusively to supplemental-register entries. The approved linked-revision policy also requires a reference, reason, author, and timestamp, with owner authorization for post-freeze revisions/status changes. Decision 4B (approved; approval date not recorded) defines annotation `Record.status` as `draft`, `approved`, or `rejected`, with `approved` meaning formal research-owner approval, and keeps supplemental-register statuses—including `pending`, `unresolved`, and `covered`—separate; `covered` means a completed coverage unit, and no mapping between the systems may be inferred. **Operational implementation remains pending:** the CLI does not enforce owner-only approval, and the schema has no revision-reference field. No schema or validator change is authorized by these decisions.
- The owner approved the policy direction that participant withdrawal and individual-record withdrawal require separate procedures, including retention and deletion consequences. Decision 3C (approval date not recorded) clarifies that deferred Group 2 retention and deletion decisions concern Group 2 annotation and reconciliation records; candidate-information retention and deletion remain governed separately by the approved B3 decisions. For Group 2 annotation and reconciliation records, retention periods, deletion schedules, audit-history retention/preservation, backup-expiry rules, and operational retention/deletion procedures remain pending; the local schema has no `withdrawn` status.
- The owner approved in principle the supplemental reconciliation register and approved its detailed Group 1 field contract, identifier profile, states/transitions, event/sign-off fields, and coverage targets on 2026-12-03. Decision 3B (approval date not recorded) clarifies that every required unit stays in its original denominator, an excluded required unit is not covered, and any such exclusion blocks the 100% gate; changing that rule requires a separate explicit owner decision. These are not annotation-schema changes and are not implemented. Operational storage, custody, access enforcement, verifier arrangements, and sign-off authority remain pending. The partial 2026-12-04 Group 2 withdrawal direction does not authorize case creation or processing; withdrawal-specific coverage status mapping and downstream analysis-output effects remain unresolved.
- Confirm the operational appointment prerequisites from the owner-approved recruitment terms: voluntary participation; project and workload disclosure; selection/conflict review; explicit acceptance; and separate recruitment-contact and identity-custodian roles. No human is appointed and candidate-information collection remains unauthorized until its safeguards are approved and verified.
