# Phase 9.8 Readiness Specifications and Exit Checklists

**Prepared:** 2026-12-03  
**Status:** Guidelines v2 formally approved 2026-12-06 and effective 2026-12-07; not frozen. Group 1 register data contract APPROVED (2026-12-03); Group 2 partial withdrawal policy APPROVED (2026-12-04), with retention/deletion deferred for Group 2 annotation and reconciliation records and case operations deferred; candidate-information retention/deletion remains governed separately by B3; Group 3 partial policy approval recorded (2026-12-04), with all appointments, configuration, and execution deferred
**Scope:** Reconciliation, submission freeze, v2 release, Phase 9 exit, and separate E6/E7 gates

This document defines work that can be prepared before human appointments. It does not create a reconciliation result, appoint roles, begin annotation, generate hashes, freeze any data or guideline, or authorize Phase 10.

## Readiness review: work possible without appointments

| Preparation task | Can be prepared now? | Actual completion state |
|---|---|---|
| Specify the reconciliation artifact and deterministic input sets | Yes | Group 1 register data contract approved 2026-12-03; manifest structure/counts were checked read-only. No reviewer coverage artifact generated. |
| Draft submission freeze, inventory, and verification steps | Yes | Procedure drafted below; no submission has been frozen and no checksum was calculated. |
| Formal v2 approval/effective-date checklist | Yes | Checklist and owner approval/effective date are recorded below; separate freeze and operational gates remain pending. |
| Draft Phase 9 and separate E6/E7 exit criteria | Yes | Checklists drafted below; gates remain pending. |
| Appoint reviewers, adjudicator, coordinator, custodians, operators | No | Human decision/acceptance required. |
| Configure Windows accounts, ACLs, audit, backup, or identity protection | No | Owner approval and authorized administrator required; current ACLs fail isolation. |
| Complete reviewer reconciliation, annotation, agreement analysis, or freeze | No | Requires appointments, controls, annotation, and frozen submissions. |

## 1. Paragraph and occurrence reconciliation artifact specification

### 1.1 Read-only manifest findings

The local `data/benchmarks/musique/v1.0/annotations/smoke_20` manifests were inspected without writing data:

- `questions.json` has 20 question entries. Each entry contains `question_id` and `candidate_occurrences`; each occurrence is an index/paragraph-ID pair.
- `paragraph_tasks.json` has 391 entries keyed by `paragraph_id`, with `provenance.source_sha256`, `provenance.paragraph_sha256`, and `question_ids`.
- `blind_context.json` has 391 paragraph entries with `paragraph_id`, `title`, `original_text`, and `paragraph_sha256`.
- A read-only set comparison found 391 distinct paragraph IDs and 400 distinct `(question_id, paragraph_id)` pairs. The `paragraph_tasks.json` `question_ids` map agreed with the question candidate-occurrence list for all paragraph IDs (zero mismatches in this check).

These are expected-unit counts only. They do not establish reviewer coverage, human judgments, or evidence validity. Do not copy answers or supporting-fact labels into the reconciliation artifact.

### 1.2 Approved Group 1 artifact contract and operational status

On 2026-12-03 the owner approved the detailed Group 1 supplemental-register data contract in §§1.2.1–1.2.2, including its versioned bundle and manifest, three logical ledgers, field definitions, identifier profile, unit granularity, entry types, unit and entry states and transitions, validation and coverage rules, provenance/event fields, and sign-off fields. This is approval of a documented data contract, not implementation of an application schema, bundle-generation workflow, or operational reconciliation process. The approved register links reconciliation units, claims/spans, both reviewer records, provenance, adjudication, resolution, and sign-off. Storage, custody, access controls, verifier arrangements, operational sign-off, retention procedures, and other prerequisites remain pending or deferred.

1. **Run manifest:** use the approved field contract in §1.2.1 for dataset/cohort and guideline release identifiers, input manifest and inventory references, reviewer pseudonyms, freeze references, artifact version, and related manifest metadata. Do not place real names or identity mappings here.
2. **Paragraph-ID coverage ledger:** one expected unit for each `paragraph_id` in `paragraph_tasks.json` (391 per reviewer). The approved fields and state definitions are in §§1.2.1–1.2.2.
3. **Question–paragraph occurrence ledger:** one expected unit for each distinct pair derived from `questions.json` `question_id` and `candidate_occurrences[*][1]` (400 per reviewer). The approved fields and state definitions are in §§1.2.1–1.2.2.
4. **Question-plan coverage ledger:** one expected unit per `question_id` (20 per reviewer), using the approved unit and record-reference fields in §§1.2.1–1.2.2.
5. **Blind-draft binding crosswalk:** the approved contract records source blind-draft identity, bound annotation identity, reviewer pseudonym, question/paragraph identity, provenance, dependent entity/span/relation references, and binding-event reference. Preserve the source draft and do not rewrite its decision or authorship.
6. **Disagreement/adjudication ledger:** the approved contract links the reconciliation unit, claim/span, both reviewer records, provenance, adjudication, resolution, and sign-off. Its approved fields and states are specified in §§1.2.1–1.2.2. This is a supplemental register contract, not an amendment to existing annotation schemas.
7. **Summary and sign-off:** use the approved contract's summary and sign-off fields to report expected, covered, missing, duplicate, unmatched, and excluded counts for each denominator, plus required reconciliation and verification evidence.

The field contract is approved as documentation but is not an implemented schema or workflow. No bundle has been generated and no operational reconciliation is authorized. The artifact must not add answer text, gold support flags, or evaluator labels.

The subsequent Decision 27 approval of 2026-12-20 incorporates the clarification contract in §1.2.3. It does not change the historical scope of the 2026-12-03 approval.

### 1.2.1 Approved Group 1 reconciliation/disagreement register contract

**Authority boundary:** On 2026-12-03 the owner approved in principle the required links and approved the detailed Group 1 register data contract below. This approval covers the specified field names, canonical identifier algorithm, unit and entry states/transitions, validation and coverage rules, event fields, and sign-off fields. It does not change `musique-human-pilot-v1`, existing JSONL annotation ledgers, frozen reviewer snapshots, or historical records. Decision 3B (approved; approval date not recorded) sets the treatment of explicitly excluded required units at the 100% coverage gate. Decision 3C (approved; approval date not recorded) clarifies that deferred Group 2 retention/deletion decisions apply to Group 2 annotation and reconciliation records; candidate-information retention and deletion remain governed separately by B3. The owner partially approved Group 2 withdrawal policy on 2026-12-04; operational withdrawal mapping and downstream analysis-output effects, Group 2 retention/deletion procedures, and Group 3 operational governance remain pending or deferred.

Use the approved versioned supplemental bundle with a manifest and three logical ledgers. JSONL is the approved ledger serialization. The storage location and technical access enforcement are not selected or configured and remain operational-governance decisions.

#### Bundle manifest `bundle_manifest.json`

Approved exact fields: `register_schema_version` (literal `musique-reconciliation-register-v1`), `bundle_id` (UUIDv4, unique), `bundle_version` (positive integer starting at 1), `supersedes_bundle_id` (UUID or null), `dataset` (literal `musique-ans`), `dataset_version` (literal `v1.0`), `cohort_id` (literal `smoke_20`), `guideline_id`, `guideline_release_ref`, `input_manifest_refs` (references to the approved input manifests and their existing inventories), `reviewer_a_snapshot_id`, `reviewer_b_snapshot_id`, `freeze_attestation_refs` (two verified freeze record references), `expected_counts` (`paragraph_ids: 391`, `question_paragraph_pairs: 400`, `question_plans_per_reviewer: 20`), `owner_policy_decision_ref` (2026-12-03 policy-direction decision record), `created_at`, and `created_by` (role pseudonym). Optional `adjudication_snapshot_id` and `adjudication_freeze_ref` are null until adjudication is separately frozen. No real names, identity mappings, answer text, decomposition answers, or support labels belong in this manifest. The owner approved the listed manifest field names and version literals on 2026-12-03.

#### A. `reconciliation_units.jsonl`

One row for every required coverage unit, independent of whether it has a disagreement. Approved exact fields:

| Field | Type / constraint | Purpose |
|---|---|---|
| `bundle_id` | UUID | Identifies the reconciliation release shared by unit, entry, event, and sign-off rows. |
| `unit_id` | UUID | Stable identifier for one denominator unit. Approved UUIDv5 formula below. |
| `unit_key` | String | Compact UTF-8 JSON array, serialized without spaces and with `ensure_ascii=false`: `paragraph`: `["paragraph","musique-ans","v1.0","smoke_20","{paragraph_id}"]`; `pair`: `["pair","musique-ans","v1.0","smoke_20","{question_id}","{paragraph_id}"]`; `plan`: `["plan","musique-ans","v1.0","smoke_20","{question_id}"]`. Preserve IDs exactly; no Unicode normalization or case-folding. |
| `unit_type` | Enum: `paragraph_id`, `question_paragraph_pair`, `question_plan` | Determines the denominator and required key fields. |
| `question_id` | String or null | Required for pair and plan units; null for paragraph-ID units. |
| `paragraph_id` | String or null | Required for paragraph-ID and pair units; null for plan units. |
| `candidate_occurrence_indices` | Array of nonnegative integers | Informational references for a pair; does not change the distinct-pair denominator. Empty for paragraph and plan units. |
| `expected` | Boolean | True for every manifest-derived required unit; exclusions do not change this flag. |
| `reviewer_a_state` | Approved enum: `pending`, `covered`, `missing`, `duplicate`, `unmatched`, `excluded` | Reviewer A's unit state; approved meanings below. |
| `reviewer_b_state` | Approved enum: `pending`, `covered`, `missing`, `duplicate`, `unmatched`, `excluded` | Reviewer B's unit state; approved meanings below. |
| `reviewer_a_record_refs` | Array of record references | Reviewer A records relevant to the unit; may be empty if missing. |
| `reviewer_b_record_refs` | Array of record references | Reviewer B records relevant to the unit; may be empty if missing. |
| `source_sha256` | 64 lowercase hexadecimal characters | Dataset source hash copied from the pinned task/source manifest. |
| `paragraph_sha256` | 64 lowercase hexadecimal characters | Exact original paragraph hash from the pinned task/source manifest. |
| `crosswalk_refs` | Array of UUIDs | References to source blind-draft and question-bound annotation crosswalk entries. |
| `exception_reason` | String or null | Explanation for duplicate, unmatched, missing, or excluded observations; cannot reduce an approved denominator. |
| `created_at` | timezone-aware timestamp | Bundle creation time. |
| `created_by` | pseudonym/role string | Coordinator role pseudonym; no real name or identity mapping. |

Each `reviewer_*_record_refs` item has approved fields: `snapshot_id` (UUID), `annotation_id` (the existing immutable `Record.annotation_id` UUID), `record_kind` (existing kind), `record_status` (`draft`, `approved`, or `rejected` as stored in the frozen submission), `source_draft_id` (UUID or null), and `selected_final` (Boolean). Appendix B requires one reviewer-designated final submission per task, selected before comparison. That methodology identifies the reviewer submission selected for comparison; it does not itself determine register-record selection or finalization authority. Decisions 23–24 separately assign final register-record selection and finalization authorization to the Research Owner. Reviewer-designated submissions are supporting inputs, not automatic selections. A selected final record must not remain `draft`; selection does not finalize it. Do not change frozen source `Record` data or its stored status to add these fields. See §1.2.3.

Approved unit-state meanings: `pending` means no final unit reconciliation is recorded; `covered` means the designated final record references exist and pass applicable structural/provenance checks; `missing` means an expected unit has no reviewer record; `duplicate` means more than one candidate final record remains unresolved; `unmatched` means a record cannot be bound to the expected manifest unit; `excluded` records an explicit exclusion and reason but still counts as uncovered for the 100% gate. The owner approved these state meanings and the explicitly enumerated entry-state transitions on 2026-12-03. The subsequent reviewer unit-state transition contract is recorded in §1.2.3. `withdrawn` is a disagreement-entry state, not a seventh reviewer unit state. Its operational use requires a separately approved withdrawal procedure; this register approval does not establish retention or deletion behavior. The unit row has independent A/B states so one reviewer's record cannot establish the other's coverage.

Approved stable ID formula: `unit_id = UUIDv5(NAMESPACE_URL, "neurograph-rag:musique:reconciliation:v1:" + unit_key)`. `entry_key` is compact JSON `["entry", str(unit_id), entry_type, claim_key_or_null, sorted_A_annotation_UUID_strings, sorted_B_annotation_UUID_strings]`, using the same UTF-8/compact/no-normalization serialization; UUID strings use lowercase canonical hyphenated form and each reviewer list is sorted lexicographically within its reviewer role. `entry_id = UUIDv5(NAMESPACE_URL, "neurograph-rag:musique:reconciliation-entry:v1:" + entry_key)`. Freeze these prefixes and serialization as part of the owner-approved contract before generating IDs; changing them requires a new register version, not reassignment of existing IDs. The owner approved this identifier profile on 2026-12-03. It is a register contract, not a production implementation.

#### B. `disagreement_register.jsonl`

One row per disagreement, unmatched comparison, or withdrawal/supersession action that affects reconciliation. Approved exact fields:

| Field | Type / constraint | Purpose |
|---|---|---|
| `bundle_id` | UUID | Joins the row to its bundle. |
| `entry_id` | UUID | Stable entry identifier using the approved UUIDv5 formula above. The identifier profile was approved on 2026-12-03. |
| `entry_key` | String | Exact compact JSON key above. Used for duplicate detection; reviewer record UUIDs are references, never entity identity. |
| `unit_id` | UUID | Foreign key to exactly one `reconciliation_units.jsonl` row. |
| `entry_type` | Approved enum: `disagreement`, `unmatched`, `record_withdrawal`, `participant_withdrawal`, `revision` | Distinguishes why the entry exists. The enum is part of the owner-approved Group 1 register contract dated 2026-12-03. |
| `claim_key` | String or null | Stable prospective comparison key from the approved annotation methodology; null if the issue is not claim-specific. |
| `reviewer_a_record_ids` | Array of UUIDs | Existing A annotation IDs relevant to the entry; one or more for disagreement, may be empty for unmatched. |
| `reviewer_b_record_ids` | Array of UUIDs | Existing B annotation IDs relevant to the entry; one or more for disagreement, may be empty for unmatched. |
| `span_refs` | Array of objects | Each object: `reviewer_id` (`reviewer-a`/`reviewer-b`), `annotation_id`, `paragraph_id`, `start`, `end`, `quote`. Values must point to exact `Span.excerpt` data in the respective frozen source record; no excerpt hash is introduced. |
| `provenance_refs` | Array of objects | Each object: `annotation_id`, `source_sha256`, `paragraph_sha256`, `snapshot_id`, and `input_manifest_ref`. Values must match the frozen annotation and approved source manifest. |
| `adjudication_record_id` | UUID or null | Existing adjudicator-authored `Disagreement.annotation_id`; null until adjudicated. |
| `adjudicator_id` | Pseudonym `adjudicator-1` or null | Role pseudonym only; no identity data. Must match author metadata on the adjudication record. |
| `resolution_ref` | UUID or null | Must equal `adjudication_record_id`; the authoritative resolution text remains in the existing `Disagreement.resolution`. |
| `retained_record_ids` | Array of UUIDs | Must match the existing adjudication record's `retained_ids`; empty before adjudication. |
| `entry_state` | Approved enum: `unresolved`, `resolved`, `withdrawn`, `superseded` | Supplemental register state, not a value for the existing annotation `Record.status`. Semantics and transitions were approved by the owner on 2026-12-03. |
| `withdrawal_scope` | Enum `record`, `participant`, or null | Distinguishes record withdrawal from participant withdrawal. Exactly one may be set for `entry_type` withdrawal cases. |
| `withdrawal_case_ref` | Opaque UUID or null | Reference to a separately governed withdrawal case; must not contain real identity/contact details. The external case store, custody, retention, and meaning are not approved or configured. |
| `supersedes_entry_id` | UUID or null | Prior register entry replaced by this entry; old entry and its events remain preserved. |
| `superseded_by_entry_id` | UUID or null | New entry that supersedes this one; reciprocal links are validated. |
| `resolution_summary` | String or null | Coordinator-readable summary, not a substitute for the adjudication record. No free-text field may contain answers or support labels. |
| `created_at` | timezone-aware timestamp | Entry creation time. |
| `created_by` | pseudonym/role string | Coordinator or adjudicator pseudonym; must match authorized activity. |

`unresolved` means the comparison has not received a final adjudication. `resolved` means an adjudication record and resolution are linked and the selected disposition is complete. `withdrawn` means an approved record-withdrawal process or participant-withdrawal process applies; it does not mean erase a frozen source record or convert the annotation to a negative decision. `superseded` means a later register entry replaces this entry for current reconciliation while both remain traceable. The approved initial state is `unresolved`; approved transitions are `unresolved → resolved`, `unresolved → withdrawn`, `resolved → withdrawn`, `unresolved → superseded`, and `resolved → superseded`; `withdrawn` and `superseded` are terminal states, with any correction represented by a new linked entry. The owner approved these definitions and transitions on 2026-12-03 as register lifecycle semantics. A `withdrawn` state is usable only when a separately approved record- or participant-withdrawal procedure applies. This approval does not decide withdrawal handling, retention, deletion, or frozen-copy treatment.

Record withdrawal is scoped to an annotation record or set of records and must point to the affected annotation UUIDs. Participant withdrawal is scoped to the person's participation and may affect multiple records; under the approved register representation, it is recorded as one entry per affected reconciliation unit, all pointing to the same opaque `withdrawal_case_ref`. The identity-to-pseudonym mapping and withdrawal rationale stay outside this register in a restricted, separately governed store. The register may carry only an opaque case reference and the minimum record/pseudonym references approved for research traceability.

**Owner decision, 2026-12-04 — partial policy approval:** Individual-record withdrawal and participant withdrawal are separate and use the proposed register links. Frozen reviewer snapshots and packages remain unchanged; future-analysis-only handling is the default. Withdrawn records are excluded from future analyses in principle. Decision 3B separately fixes the coverage-gate treatment of a required unit marked `excluded`; how withdrawn records are represented in coverage and the downstream analysis-output effects remain unresolved.

**Explicitly deferred:** retention periods and deletion rules for Group 2 annotation and reconciliation records; operational use of `withdrawal_case_ref`, including external case-store custody, storage, access, retention, and deletion controls; audit-history retention and preservation procedure; and role appointments, operational responsibilities, and sign-off authority. Candidate-information retention and deletion remain separately governed by the approved B3 decisions. Decision 3C does not finalize retention periods, deletion schedules, audit-history retention/preservation policy, backup-expiry rules, or operational retention/deletion procedures for Group 2 annotation and reconciliation records. The approved Group 1 state/event fields do not authorize withdrawal-case creation or processing. Do not collect candidate or participant information or create/process withdrawal cases under this draft.

The later partial Group 3 decision dated 2026-12-04 approves specified access responsibilities and the owner closure-authority role/proposed sign-off sequence in principle. It does not appoint anyone or authorize operational sign-off, withdrawal-case operations, or implementation of the deferred Group 2 items.

#### C. `register_events.jsonl` and sign-off rows

The approved audit log is append-only at the workflow level; no in-place event update or deletion. The event data contract does not establish audit-history retention or a preservation procedure; those are explicitly deferred by the 2026-12-04 Group 2 decision. Each event row has: `bundle_id`, `event_id` (UUIDv4), `entry_id` or `unit_id` (except bundle-level `signoff_recorded`, which references `bundle_id` only), `sequence` (positive integer unique within the entry/unit for ordinary events; see §1.2.3 for the independent sign-off domain), `event_type` (approved enum: `unit_created`, `record_bound`, `final_selected`, `entry_opened`, `state_changed`, `adjudication_linked`, `record_superseded`, `withdrawal_linked`, `signoff_recorded`), `previous_state`, `new_state`, `actor_pseudonym`, `actor_role`, `occurred_at` (timezone-aware), `reason`, `source_record_ids` (array), `result_record_id` (UUID or null), and `supersedes_event_id` (UUID or null). Revisions create a new annotation record UUID and an event linking the prior and new record IDs; final adjudication creates/links a distinct adjudicator `Disagreement` record and a new event. Frozen reviewer source records and snapshots are never edited. Cryptographic event digests or external anchoring are not specified here and would require separate approval.

`reconciliation_units.jsonl` and `disagreement_register.jsonl` are immutable projections for one bundle version. A correction creates a new bundle version with a new `bundle_id` and a `supersedes_bundle_id` reference; it does not replace prior package files. Events capture changes between versions. The owner approved this versioning rule on 2026-12-03. Neither versioning nor workflow-level append-only behavior provides cryptographic tamper protection.

Sign-off is represented as append-only sign-off events with the following approved fields: `signoff_id` (UUIDv4), `bundle_id`, `signoff_role` (`reviewer_a`, `reviewer_b`, `adjudicator`, `coordinator`, `independent_verifier`, `owner_closure_authority`), `signer_pseudonym`, `scope`, `decision` (`accept`, `reject`, `return_for_correction`), `occurred_at`, `evidence_refs`, and `notes`. The sign-off fields are approved as part of the Group 1 register data contract. On 2026-12-04 the owner approved in principle the owner-closure-authority role and proposed sign-off sequence. Named people, appointments, role-specific attestations, operational sign-off, and closure execution remain pending; no signatory is appointed. Append-only workflow records and bundle versioning do not provide cryptographic tamper protection.

#### Identifier and relationship rules

- `annotation_id` and the existing span/entity/relation UUIDs are copied from source records and are never regenerated by the register. The adjudication record ID is the existing `Disagreement.annotation_id`.
- `paragraph_id` is copied exactly from the manifest. `question_id` is copied exactly from `questions.json`. The question-paragraph pair key is the exact ordered tuple `(question_id, paragraph_id)`; occurrence indexes do not create extra units.
- `claim_key` is the preregistered key used by agreement methodology; do not derive or change it after seeing the other reviewer's record. A span reference is validated by its existing annotation UUID plus exact `start`, `end`, and `quote` in the frozen record.
- A record reference must resolve to exactly one named reviewer snapshot and record. Reviewer A and B references must retain their own author pseudonyms; reviewer-specific UUIDs are not used as entity identity.
- Provenance links include dataset/cohort, source and paragraph hashes, original offsets and exact excerpt references, snapshot ID, and input-manifest reference. The register adds no quote hash and does not normalize, repair, or reconstruct source data.

### 1.2.2 Coverage and validation rules for the approved register contract

The bundle must include manifest-derived expected unit rows: exactly 391 distinct `paragraph_id` units, 400 distinct `(question_id, paragraph_id)` units, and 20 `question_plan` units **per reviewer**. These are the fixed prepared target sets. Only `covered` contributes to the coverage numerator; missing, duplicate, unmatched, or superseded annotations do not reduce denominators. Under Decision 3B (approved; approval date not recorded), every required unit remains in its original denominator; marking a required unit `excluded` records its status and reason only, does not count as covered, and does not reduce the denominator. Any excluded required unit prevents the 100% coverage gate from passing. Changing this rule requires a separate explicit owner decision. The 2026-12-04 Group 2 withdrawal decision leaves unresolved how withdrawn records are represented in coverage status/counts and the downstream analysis effects; do not infer a withdrawal-specific status or silently remove expected units. A unit may occur in one 391-ID set and multiple 400-pair units; paragraph coverage does not imply coverage of every pair.

Approved register-contract validation rules:

1. Reject duplicate `bundle_id`, `unit_id`, `entry_id`, `event_id`, or sign-off ID; duplicate canonical `unit_key` or `entry_key`; broken foreign keys; nonreciprocal supersession links; event sequence gaps/reordering in the original entry/unit sequence domain; and illegal or owner-unapproved state transitions. For `signoff_recorded`, apply the independent bundle-wide strictly increasing, non-reused sequence rule in §1.2.3, including when events are interleaved. Do not reset or renumber original entry/unit sequences.
2. Re-derive exact expected unit sets from the approved manifests. Reject unknown IDs, missing required units, invalid question–paragraph pairs, duplicate unit rows, or counts that differ from 391/400/20. Preserve exceptions and reasons; do not silently drop rows or lower a denominator.
3. Verify each reviewer record reference resolves in that reviewer's frozen snapshot, has the correct author pseudonym, dataset/version, question/paragraph membership, record kind, and status. Reject cross-reviewer substitution, mutable/live-workspace references, and reviewer-designated final submission selection after comparison began. This timing rule does not conflate that selection with Research Owner register-record selection under Decisions 23–24.
4. Compare `source_sha256` and `paragraph_sha256` against the pinned source/task manifests. For each source-backed span reference, verify `0 <= start < end <= len(original_text)` in Unicode code points and exact equality `original_text[start:end] == quote`; reject missing or mismatched source material. `SOURCE_UNAVAILABLE` is not qualifying support.
5. Verify claim keys and span IDs against the source records. Reject a `claim_key` invented or changed after comparison, span refs attached to another paragraph, invalid offsets, altered quotes, or relation/plan evidence that references a non-approved or non-`SUPPORTED` span where the existing validator requires approved support.
6. For an inter-reviewer disagreement, require at least one designated Reviewer A and one designated Reviewer B record plus a valid reconciliation unit. If adjudicated, require an adjudicator-authored `Disagreement` record, `record_ids` matching the union of the register's A/B record IDs, `retained_ids` a subset of those IDs, resolution text matching the linked record, and target statuses consistent with the existing validator (retained targets approved; non-retained targets rejected). Do not permit the adjudicator to be either source record's author.
7. Reject adjudication access/release events before both reviewer freeze attestations. Preserve both frozen inventories and source records unchanged. Reject any event that overwrites a frozen record or loses the revision/adjudication link.
8. The register contract specifies an opaque `withdrawal_case_ref` and `withdrawal_scope`, and prohibits identity/contact data in the register. Operational use of the reference and case store is deferred; no case may be created or processed under this draft. Decision 3B fixes the 100% coverage-gate effect for any required unit marked `excluded`; Group 2 questions about representing withdrawn records in coverage and their downstream analysis effects remain unresolved. Under Decision 3C, deferred Group 2 retention/deletion concerns Group 2 annotation and reconciliation records; candidate-information retention/deletion remains governed separately by B3. For Group 2 annotation and reconciliation records, retention periods, deletion schedules, audit-history retention/preservation, backup-expiry rules, and operational procedures remain unresolved.
9. For `superseded`, require the replacement entry/record reference and preserve the prior entry, events, snapshots, and inventories. Do not represent supersession as deletion or mutate historical reviewer data.
10. Reject any field containing MuSiQue answer text, decomposition answers, supporting-fact labels, `is_supporting` flags, or evaluator-only information. Reject unregistered pseudonyms and sign-offs by unappointed roles.

**Negative test cases required before adoption:** missing/extra paragraph or pair unit; same paragraph incorrectly counted as one occurrence across multiple questions; duplicate register unit/entry; wrong reviewer snapshot or swapped A/B UUID; claim/span points to the wrong paragraph; source hash mismatch; off-by-one Unicode offset or quote mismatch; nonexistent/unauthorized adjudication record; retained ID outside `record_ids`; adjudicator also authored a compared record; attempt to open adjudication before the second freeze; revision overwrites a frozen record or lacks a supersession link; record withdrawal encoded as participant withdrawal (or vice versa); participant identity/contact inserted in the register; a withdrawn unit silently removed from denominators; superseded entry deleted; answer/support label leakage; invalid signatory; and incomplete audit sequence. These are specified tests only; none was run or implemented in this task.

**Access and responsibility status:** On 2026-12-04 the owner approved reviewer isolation until both submissions are frozen; a separate freeze operator creates snapshots/inventories after reviewer attestations; coordinator access to pseudonymous frozen materials and the crosswalk is post-freeze and reconciliation-limited; adjudicator access follows independent verification of both freezes and is limited to approved frozen packages/comparison materials; and verifier access is read-only and limited to relevant evidence/test objects. The coordinator owns reconciliation subject to the approved-in-principle sign-off sequence. These controls are not configured or operationally authorized. The access roles are:

| Role | Proposed register/submission access | Decision status |
|---|---|---|
| `reviewer-a` | Own active workspace only before both freezes; no Reviewer B or adjudication content. | Isolation policy owner-approved; accounts and enforcement not implemented. |
| `reviewer-b` | Own active workspace only before both freezes; no Reviewer A or adjudication content. | Isolation policy owner-approved; accounts and enforcement not implemented. |
| `adjudicator-1` | No live submission access; may access only the approved frozen packages and comparison materials after both freezes are independently verified. | Timing and material-scope policy approved 2026-12-04; release mechanism and enforcement pending. |
| Coordinator | Owns manifest-derived reconciliation and crosswalk. May access pseudonymous frozen materials and the crosswalk only after both reviewer submissions are frozen, and only as needed for reconciliation. | Post-freeze, reconciliation-limited access policy approved 2026-12-04; coordinator unappointed and access not provisioned. |
| Independent verifier | Read-only access limited to relevant evidence and test objects for independently checking references, coverage, provenance, controls, and sign-off; produces a dated report with findings, evidence references, scope, and limitations. Must be a different person from the archive operator, must not perform archive-operation duties, and must remain separate from all other configurators. | Scope and report contents approved 2026-12-04; Decision 3D's archive-operator exception is clarified by Decision 3E (both approval dates not recorded); verifier unappointed and access not provisioned. |
| Identity custodian | No identity data in this register. Any separately governed withdrawal reference is opaque; identity mapping remains in a separate restricted location. | Under Decision 3D (approval date not recorded), separate from the coordinator, administrator, and backup roles; custodian and storage unappointed/unconfigured; collection unauthorized. |
| Owner closure authority | Receives final verification and sign-off summary; does not edit frozen source submissions; serves as governance-conflict escalation authority. | Role approved in principle 2026-12-04. Decisions 25–26 require separate written appointments and workflow-specific sequence approval; no person appointed and operational sign-off remains pending. |

The approved 2026-12-04 Group 3 directions limit coordinator access to pseudonymous frozen materials and the crosswalk after both submissions are frozen, for reconciliation; limit adjudicator access to approved frozen packages and comparison materials only after both freezes are independently verified; and limit the independent verifier to read-only access to relevant evidence and test objects. Decision 3D (approved in principle; approval date not recorded) clarifies the boundaries: the identity custodian is separate from the coordinator, administrator, and backup roles; the verifier is separate from configurators except for the narrowly defined archive-operator function; and the archive administrator is separate from ordinary Windows administrators and annotation roles. Decision 3E (approved; approval date not recorded) preserves the earlier owner-approved archive-operation/independent-verification separation: the archive operator may perform only narrowly defined archive-operation duties and must be a different person from the verifier; the verifier must not perform archive-operation duties and remains separate from all other configurators. Decision 3D's exception does not permit the verifier to perform archive operations or weaken verifier separation; it creates no additional archive-operator permissions. These boundaries remain subject to feasibility assessment and independent verification. The separate freeze operator creates snapshots and inventories after reviewer attestations. The verifier provides a dated report with findings, evidence references, scope, and limitations. The coordinator maintains the bundle; the adjudicator records adjudication only after the gate. Owner closure authority receives the sign-off package and is the governance-conflict escalation role. The owner approved planning only for Windows 11 Home/NTFS access enforcement and verification. Appointments, actual access controls, identity-mapping storage, retention/deletion, audit/backup/archive configuration, and operational sign-off remain pending or deferred. The local CLI does not enforce authentication, filesystem isolation, freeze, append-only history, or register permissions.

### 1.2.3 Subsequent Group 1 clarification approval — 2026-12-20

Decision 27 formally approves the consolidated documentation contract in [the Group 1 clarification proposal](phase_9_8_group1_register_contract_clarification_proposal.md), incorporating Decisions 1–26 and the corrected evidence cross-reference. The 2026-12-03 approval remains the original contract approval. This subsequent approval does not authorize runtime implementation, schema changes, reviewer annotation, ingestion, candidate-information collection, operational sign-offs, appointments, Phase 9.8 closure or Phase 10. Operational prerequisites and deferred Group 2 matters require separate approval and evidence.

Decisions 1–2 were approved 2026-12-11, Decisions 3–6 on 2026-12-14, and Decisions 7–27 on 2026-12-20. The following clarifications supplement the original contract without changing historical records.

#### Manifest references — Decisions 1–5

Use structured JSON objects for references requiring multiple components and repository-relative paths with forward slashes. These conventions add no fields, identifiers, release numbers, hashes or checksum requirements.

`guideline_release_ref` is the single path string `docs/research/musique-annotation-guidelines-v2.md`. It identifies the approved source document, not a frozen package or cryptographic integrity record.

`input_manifest_refs` is a required, non-null array of structured objects with at least one entry and no fixed maximum. Each object has required, non-empty repository-relative `manifest_ref` and `inventory_ref` path strings. Each pair links one approved input manifest to its corresponding existing inventory. Manifest paths are unique across the array, inventory paths are unique across the array, and pairing is one-to-one. There is no reviewer identity binding.

`freeze_attestation_refs` is an array of exactly two structured objects. Each has `reviewer` (`reviewer_a` or `reviewer_b`) and required repository-relative path string `attestation_ref` identifying that reviewer's verified freeze attestation. Both reviewer bindings are mandatory. Example paths are placeholders, not existing artifacts. These rules add no fields, identifiers, hashes or checksum requirements and authorize no freeze or operational activity.

#### Reviewer unit states — Decisions 6–7 and 15–22

Initialize `reviewer_a_state` and `reviewer_b_state` to `pending` independently for each newly created unit. The six approved unit states and their meanings remain those in §1.2.1. `withdrawn` is not a seventh reviewer unit state; it is a disagreement-entry state subject to separately governed withdrawal handling. Entry-state transitions remain separate.

| Current → next | `pending` | `covered` | `missing` | `duplicate` | `unmatched` | `excluded` |
|---|---|---|---|---|---|---|
| `pending` | Prohibited | Permitted | Permitted | Permitted | Permitted | Permitted |
| `covered` | Prohibited | Prohibited | Permitted | Permitted | Permitted | Permitted |
| `missing` | Prohibited | Permitted | Prohibited | Permitted | Permitted | Permitted |
| `duplicate` | Prohibited | Permitted | Permitted | Prohibited | Permitted | Permitted |
| `unmatched` | Prohibited | Permitted | Permitted | Permitted | Prohibited | Permitted |
| `excluded` | Prohibited | Permitted | Permitted | Permitted | Permitted | Prohibited |

“Permitted” identifies an approved path subject to the evidence and history rules below. “Prohibited” identifies a prohibited state-change event. “Separate decision” means a path requires a separate owner decision. No cells retain that label after Decision 22. Remaining in the same state is valid. A self-transition is not an authorized state-change event, and no `state_changed` event is emitted when the state remains unchanged. The diagonal cells prohibit the event and leave the state unchanged.

#### Approved evidence for permitted paths

| Current → next | Trigger and required evidence |
|---|---|
| `pending` → `covered` | The reviewer’s designated final record references exist in that reviewer’s frozen snapshot and pass applicable structural and provenance checks. |
| `pending` → `missing` | The expected unit is in the pinned manifest and the reviewer’s frozen submission has no record for it. Record the checked snapshot and the reason for the missing result. |
| `pending` → `duplicate` | More than one candidate final record remains unresolved for that reviewer and unit. Retain the relevant candidate references and the reason selection remains unresolved. |
| `pending` → `unmatched` | A reviewer record cannot be bound to the expected unit. Preserve the traceable record reference and binding failure. Do not put an invalid binding into the unit’s reviewer record references. If the expected unit cannot be identified, leave its state unchanged and refer the case for a separate decision. |
| `pending` → `excluded` | An explicit exclusion and its reason are documented for that required unit and reviewer. Record the reason without changing `expected` or the denominator. The unit remains uncovered and blocks the 100% gate. |
| `missing` → `covered` | A designated final record is available in the correct frozen snapshot and passes the applicable checks. Preserve the prior missing finding and link the corrected projection to its prior bundle. |
| `duplicate` → `covered` | The reviewer-designated final submission was selected before comparison. The Research Owner's register-record selection is supported by existing review and provenance records, and one designated final record passes the applicable checks. Preserve prior candidate references and the resolution evidence. Decision 23 does not authorize operational selection. |
| `unmatched` → `covered` | The correct reviewer record now binds to the expected unit and passes structural and provenance checks. Preserve the earlier binding failure and the evidence for the corrected binding. |
| `missing` → `duplicate` | Decision 15 permits this path independently for each reviewer when subsequent review establishes that the unit is a duplicate and existing evidence and provenance rules support reclassification. `duplicate` does not count as covered, and the denominator is unchanged. |
| `missing` → `unmatched` | Decision 16 permits this path independently for each reviewer when subsequent assessment establishes that the unit cannot be matched to the intended source or target and existing evidence and provenance rules support reclassification. `unmatched` does not count as covered, and the denominator is unchanged. |
| `duplicate` → `missing` | Decision 17 permits this path independently for each reviewer when subsequent review establishes that the previous duplicate classification was incorrect and the unit is actually missing. Existing evidence and provenance rules must support the correction. `missing` does not count as covered, and the denominator is unchanged. |
| `duplicate` → `unmatched` | Decision 18 permits this path independently for each reviewer when subsequent review establishes that the duplicate classification was incorrect and the unit cannot be matched to the intended source or target. Existing evidence and provenance rules must support the correction. `unmatched` does not count as covered, and the denominator is unchanged. |
| `unmatched` → `missing` | Decision 19 permits this path independently for each reviewer when subsequent review establishes that the unmatched classification was incorrect and the unit is actually missing. Existing evidence and provenance rules must support the correction. `missing` does not count as covered, and the denominator is unchanged. |
| `unmatched` → `duplicate` | Decision 20 permits this path independently for each reviewer when subsequent review establishes that the unmatched classification was incorrect and the unit is actually a duplicate. Existing evidence and provenance rules must support the correction. `duplicate` does not count as covered, and the denominator is unchanged. |
| `missing` → `excluded` | Decision 21 permits this path independently for each reviewer when existing evidence establishes that the unit meets the already-defined exclusion criteria. Existing evidence and provenance rules must support the exclusion. The unit stays in its original denominator, does not count as covered and blocks the 100% gate. |

Decision 22 additionally approves these ten paths independently for each reviewer.

1. `covered` → `missing`
2. `covered` → `duplicate`
3. `covered` → `unmatched`
4. `covered` → `excluded`
5. `duplicate` → `excluded`
6. `unmatched` → `excluded`
7. `excluded` → `covered`
8. `excluded` → `missing`
9. `excluded` → `duplicate`
10. `excluded` → `unmatched`

Existing evidence and provenance rules must support every transition. Record each change through the existing `state_changed` mechanism and preserve previous states and prior bundle versions. The coverage denominator remains unchanged. `missing`, `duplicate`, `unmatched` and `excluded` remain uncovered. An excluded required unit continues to block the 100% gate.

A transition out of `excluded` requires evidence that the original exclusion was incorrect or no longer applicable under the existing exclusion criteria, and that the destination state is supported. `excluded` → `covered` must satisfy the existing coverage requirements. No new state, field, identifier or evidence mechanism is introduced. No other transition is approved or inferred.

#### Event and version requirements

For each permitted path, record a `state_changed` event for the affected `unit_id` with the approved event fields, including `bundle_id`, `event_id`, `sequence`, `previous_state`, `new_state`, `actor_pseudonym`, `actor_role`, `occurred_at`, `reason`, `source_record_ids`, `result_record_id`, and `supersedes_event_id` as applicable. Set `previous_state` and `new_state` to the current and next states shown in the relevant evidence-table row or, for Decision 22 paths, in its separate transition list. Apply the corresponding evidence requirements, including Decision 22's conditions where applicable. Use the next valid sequence for the unit. The reason must identify the affected reviewer field and the evidence for the change. Record the applicable source record IDs and the result record ID when there is a single applicable result. An absent record cannot supply a record ID.

Bind the change to the corresponding reviewer’s frozen snapshot and record references. Check author pseudonym, dataset/version, unit membership and provenance as required by §1.2.2. For `missing`, record the checked snapshot and absence finding in the reason without fabricating a record reference. For `unmatched`, retain evidence of the binding failure through the applicable register references. A failed binding cannot be represented as a valid unit record reference.

The other reviewer's state and references remain independent. A change for one reviewer cannot establish coverage for the other.

Preserve prior bundle projections and events. A change to a saved projection uses a new bundle version with a new `bundle_id` and `supersedes_bundle_id` pointing to the prior bundle. Link the event history using `supersedes_event_id` where applicable and retain the earlier projection and its evidence. Preserve frozen reviewer records and snapshots unchanged. The event convention supplies no cryptographic tamper protection.

Decision 3B remains in force. Every required unit stays in its original denominator; `excluded` records status and reason only, counts as uncovered and blocks the 100% gate. Changing this rule requires a separate explicit owner decision. Targets remain 391 paragraph IDs, 400 distinct question–paragraph pairs and 20 plans per reviewer. Group 2 withdrawal representation and downstream effects remain deferred.

#### Sign-off records — Decisions 8–14

Each sign-off is represented as a `signoff_recorded` record variant inside the existing `register_events.jsonl`. The approved three-ledger structure is preserved. No fourth ledger or separate sign-off file is created. All previously approved sign-off field names and meanings remain unchanged. This decision approves record placement only.

1. Entry-level sign-off references the existing `entry_id`.
2. Unit-level sign-off references the existing `unit_id`.
3. Bundle-level sign-off references `bundle_id` only.
4. Bundle-level sign-offs must not fabricate an `entry_id` or `unit_id`.
5. Bundle-level `signoff_recorded` events are an explicit exception to the general event requirement for `entry_id` or `unit_id`.
6. Each sign-off has its own `event_id` and `signoff_id`, both within the corresponding `bundle_id`.
7. This decision adds no new fields or identifiers.

The existing sign-off `scope` field must be a structured JSON object with exactly one scope level and its corresponding existing identifier.

| Scope | Illustrative placeholder object |
|---|---|
| Entry | `{"level":"entry","entry_id":"<existing entry identifier>"}` |
| Unit | `{"level":"unit","unit_id":"<existing unit identifier>"}` |
| Bundle | `{"level":"bundle","bundle_id":"<existing bundle identifier>"}` |

These examples are placeholders, not actual IDs. Do not include unrelated target identifiers or introduce new top-level sign-off fields or identifiers. Decision 9's target-linkage rules remain in force.

1. The existing `evidence_refs` field is an array of repository-relative path strings.
2. Each path must point to an existing, resolvable evidence artifact.
3. Each referenced artifact must be relevant to the declared sign-off scope.
4. Preserve reviewer-snapshot and bundle provenance where applicable.
5. Do not introduce hashes, checksums or new identifiers.

1. Each `signoff_recorded` event represents exactly one sign-off.
2. Each event carries its own `event_id` and `signoff_id`.
3. Events use the existing `sequence` field within the corresponding bundle's event history.
4. Sequence values must be strictly increasing and must not be reused within a bundle.
5. Multiple sign-offs are appended as separate events.
6. Existing events must never be overwritten or reordered.
7. These rules define record ordering only. They do not establish operational approval order or signatory authority.

1. The Research Owner retains formal record and package acceptance authority.
2. An adjudicator may provide adjudication-related sign-off only within separately authorized responsibilities.
3. Reviewer sign-offs are limited to each reviewer's respective responsibilities.
4. No person receives signatory authority merely because their role appears in the register.
5. Actual appointments, named signatories and authorization evidence require separate approval and documentation before operational sign-offs.

1. Preserve the original sequence scope and uniqueness rules for existing register events associated with `entry_id` or `unit_id`.
2. Apply Decision 12's strictly increasing, non-reused sequence rule across the entire `bundle_id` for `signoff_recorded` events.
3. The two sequence domains are independent, including when ordinary register events and sign-off events are interleaved.
4. Do not reset or renumber existing entry/unit event sequences.
5. Preserve append-only history. Never overwrite or reorder existing events.
6. Use only the existing `sequence` field and existing target identifiers. No new fields or identifiers are added.

Ordinary register events retain their original entry/unit sequence scope and uniqueness rules. The independent bundle-wide sequence applies to `signoff_recorded` events, including when interleaved with ordinary events. Decision 9's bundle-only target exception remains in force. No additional fields or sequence constraints are introduced.

#### Register selection and operational prerequisites — Decisions 23–26

1. The Research Owner has final authority to select the register's final record.
2. Reviewer-designated final submissions are supporting inputs and do not automatically become the selected register record.
3. Adjudicator recommendations may inform selection but do not replace Research Owner authority.
4. Selection must be supported by existing review and provenance records.
5. Selection authority does not independently authorize operational sign-off or extend package-acceptance authority beyond previously approved governance boundaries.

1. A selected final register record must not remain in `draft` state.
2. Selection and finalization are separate actions.
3. Finalization requires existing evidence, provenance and review requirements to be satisfied.
4. Selecting a record does not automatically finalize it.
5. Only the Research Owner can authorize final selection and finalization under the approved authority boundaries.
6. This documentation decision does not authorize operational finalization or runtime changes.

1. No reviewer, adjudicator or other person is automatically appointed as a signatory.
2. Named appointments require separate written Research Owner approval.
3. Each appointment must document the person's identity, assigned role, authorized scope and authorization evidence.
4. Operational sign-offs cannot begin until appointments and authorization evidence are verified.
5. This decision does not create appointments or authorize operational sign-offs.

1. No universal operational sign-off order is assumed.
2. The required signatory sequence must be documented separately for each authorized workflow.
3. The Research Owner must approve the sequence in writing before operational sign-offs begin.
4. Each sequence must identify required roles, approval order, dependencies and evidence requirements.
5. Reviewer and adjudicator responsibilities must remain within their approved authority boundaries.
6. This decision does not authorize operational sign-offs.

Reviewer-designated final submissions are selected before comparison as supporting inputs. This does not automatically select or finalize the register's final record. A selected final register record must not remain `draft`; this does not permit changes to frozen source records or their stored `Record.status`. Actual appointments, authorization evidence and workflow-specific sequences remain pending. No operational selection, finalization or sign-off is authorized by this documentation approval.

The original annotation and supplemental-register status systems remain separate. No mapping is inferred. Group 2 withdrawal, retention, audit preservation and backup-expiry procedures remain deferred as specified above. No register, attestation, inventory or operational artifact is created by Decision 27.

### Decision 4A — Record lifecycle and authority

**Owner-approved policy direction, approved in principle; approval date not recorded.** After adjudication, the research owner has final authority to accept the completed annotation package and formal approval authority for individual annotation records. The adjudicator resolves disagreements but does not grant final record approval. At initial registration, the research owner creates/registers records and assigns the associated supplemental-register entry its initial status, normally `pending`; during annotation, the assigned reviewer updates statuses based on annotation work; after freeze, the adjudicator records disagreement-resolution outcomes. Exceptional status changes after submission freeze and post-freeze revisions require research-owner authorization. Preserve original records and history; never silently overwrite. A revision must be linked and include a revision reference, reason, author, and timestamp.

If adjudication cannot reach a defensible resolution, preserve the supplemental-register entry as `unresolved`, retain both reviewer positions and supporting evidence, do not force agreement or silently mark the record accepted, and require an explicit research-owner decision before package acceptance. Decision 4C (approved; approval date not recorded) clarifies that both this unresolved-disagreement status and Decision 4A's initial `pending` status refer exclusively to supplemental-register entries.

**Existing-contract limitation and pending implementation:** The annotation `Record.status` enum supports only `draft`, `approved`, and `rejected`; it has no `pending` or `unresolved` value and no dedicated revision-reference field. Decision 4B (approved; approval date not recorded) defines `approved` as formal research-owner approval and keeps these values separate from the supplemental register's coverage/reconciliation states. In the register, `covered` means a coverage unit has been completed; `pending`, `unresolved`, and other register states retain their register meanings. The two status systems are not interchangeable; no mapping may be inferred. The local review CLI can set `approved` or `rejected`, but it does not enforce owner-only use of `approved` and does not grant a reviewer or adjudicator research-owner authority. Documentation consistency verification remains required; operational implementation remains pending. No schema, validator, migration, or runtime change is authorized. No annotation or package acceptance is authorized.

### Decision 4B — Separate annotation and supplemental-register status systems

**Owner-approved decision; approval date not recorded.** Annotation `Record.status` remains exactly `draft`, `approved`, and `rejected`; `approved` means formal research-owner approval of the annotation record. The supplemental register retains its separate coverage/reconciliation statuses, including `pending` and `unresolved`; `covered` means that a coverage unit has been completed. These statuses are separate and not interchangeable. Do not infer a mapping between the systems. This is a documentation decision only and authorizes no application-schema, validator, migration, runtime, or operational change.

### Decision 4C — Clarify Decision 4A status referents

**Owner-approved clarification; approval date not recorded.** Decision 4A's initial `pending` status and unresolved-disagreement `unresolved` status refer exclusively to supplemental-register entries. Annotation `Record.status` remains `draft`, `approved`, or `rejected`; supplemental-register statuses remain separate, and no mapping between the two systems may be inferred. No application schema, validator, migration, or runtime change is authorized. This clarification does not authorize annotation, collection, ingestion, experiments, freeze, package acceptance, Phase 9.8 closure, or Phase 10.

### 1.3 Reconciliation rules and acceptance criteria

- Derive the expected paragraph-ID set from `paragraph_tasks.json`; derive the expected occurrence set from question candidate occurrences. Cross-check `paragraph_tasks.question_ids` against that set and preserve any mismatch for investigation.
- Select one reviewer-designated final submission per task before comparison, as required by the approved matching methodology. Preserve superseded drafts and revision history.
- A paragraph appearing under multiple questions counts once for the 391-ID denominator and once for each distinct question pair in the 400-pair denominator. Duplicate annotation rows do not increase either denominator.
- Reconcile graph paragraph drafts to bound question/pair records through the crosswalk; do not infer that one pair record proves coverage of all other occurrences of that paragraph.
- Show paragraph screening coverage, graph paragraph-ID coverage, occurrence-pair coverage, plan coverage, and source-span validation as separate measures. The owner-approved integrity targets are 391/391 IDs, 400/400 pairs, and 20/20 plans per reviewer, plus 100% exact source validation for accepted evidence.
- Mark missing, duplicate, unmatched, and excluded units explicitly, with reasons. Do not silently omit or impute units. Under Decision 3B (approved; approval date not recorded), every required unit remains in its original denominator; `excluded` records status and reason only, does not count as covered, and does not reduce the denominator. Any excluded required unit prevents the 100% coverage gate from passing. Changing this rule requires a separate explicit owner decision.
- **Acceptance:** both reviewers' expected sets exactly match the approved manifests; all 391/400/20 required units are covered by designated final records; source/provenance checks pass for every accepted evidence span; independent verifier confirms calculations and crosswalk; and, after adjudication, the research owner alone gives final annotation-package acceptance under Decision 4A (approved in principle; approval date not recorded). Only the research owner's formal approval is represented by annotation `Record.status = approved` under Decision 4B; this is separate from register unit `covered`, and no status mapping is implied. An unresolved disagreement cannot silently pass acceptance and requires an explicit research-owner decision. Any excluded required unit or other missing required unit prevents the 100% gate from passing. Group 2 questions about representing withdrawn records in coverage and downstream analysis effects remain unresolved; do not infer a pass or alter an expected set on that basis. Changing the Decision 3B rule requires a separate explicit owner decision.

The 100% target gates, detailed Group 1 register data contract, and Decision 3B exclusion rule are owner-approved. Decision 4A is approved in principle (approval date not recorded): final package and individual-record approval belong to the research owner, adjudicator resolution is separate, and unresolved disagreements require an explicit owner decision before acceptance. Decision 4B (approved; approval date not recorded) keeps annotation and supplemental-register status systems separate: `Record.status = approved` means formal research-owner approval, while register `covered` means a completed coverage unit; `pending` and `unresolved` remain register states, and no mapping may be inferred. Documentation consistency verification remains required; operational implementation and package acceptance remain pending and unauthorized. The existing record/revision schema and CLI do not enforce all approved lifecycle authority distinctions; see Decision 4A above. The 2026-12-04 Group 2 decision makes future-analysis-only handling the default and excludes withdrawn records from future analyses in principle. Decision 3C clarifies that deferred Group 2 retention/deletion applies to annotation and reconciliation records, while candidate-information retention/deletion remains separately governed by B3. How withdrawn records are represented in coverage and downstream analysis effects remain unresolved. Group 2 retention periods, deletion schedules, audit-history retention/preservation, backup-expiry rules, operational procedures, withdrawal-case operations, storage/access enforcement, appointments, and operational sign-off remain deferred or pending.

## 2. Prospective reviewer submission freeze and inventory procedure

The owner approved the freeze/access/sign-off policy sequence in principle on 2026-12-04. Decision 3A further clarifies (approval date not recorded) that the coordinator collects reviewer drafts and coordinates reconciliation without access to either live reviewer workspace or its contents; each reviewer attests to the completeness of their own submission; a separate freeze operator creates snapshots and inventories after those attestations; an independent verifier verifies both freezes; and the adjudicator receives the frozen packages and comparison materials only after both freezes are independently verified. The coordinator does not replace or independently perform the freeze operation. This remains a proposed future procedure; the CLI has no freeze/export command and does not create a complete append-only history. No operational execution is authorized.

### Preconditions

- Formal v2 approval, effective date, and separate authorization to begin annotation.
- Owner-approved preregistration, role assignments, access controls, input/guideline versions, freeze operator, independent verifier, retention, archive, and backup policy.
- Both reviewers used separate verified workspaces and could not access the other's live submission. Adjudicator access remains withheld.

### Freeze steps

1. Reviewer selects and declares one final submission per task **before comparison**, closes the workspace to edits, and attests that the selection was not made after seeing the other reviewer's judgments. Preserve all prior drafts/revisions.
2. Freeze operator records the workspace identifier, declared final record set, input/guideline release identifiers, freeze time, and operator pseudonym. Do not include the real-person mapping.
3. Copy the entire reviewer submission into a new, uniquely identified snapshot directory. Do not move, overwrite, normalize, or edit the original submission. The snapshot should include ledgers, reviewer metadata applicable to that prospective workspace, required manifests, crosswalk references, and validation report(s) required by the owner-approved package.
4. Generate an inventory of relative file path and SHA-256 for the frozen package under the separately approved procedure. This specification does not calculate any hash. Protect the inventory with the snapshot; define how the inventory itself is secured in the approved procedure.
5. An independent verifier checks that the snapshot file set matches the declaration, recomputes/checks the inventory, confirms required files and manifest bindings, and signs the freeze record. Record discrepancies without repairing the original submission; resolve them through a new versioned artifact if authorized.
6. Apply the approved read-only archive ACL and verify effective write denial for reviewers/coordinator/adjudicator as specified. Privileged administrators remain a residual trust; log administrative access. Keep a separately protected backup under the approved policy.
7. Repeat independently for the second reviewer. Do not share either package before both freeze records and inventories are verified.
8. After the independent verifier has verified both freezes and inventories, the coordinator records the two verified-freeze references. Only then may an authorized administrator grant the adjudicator access to the approved frozen packages and comparison materials, and write access to the separate adjudication workspace. Never grant access to either live reviewer directory. This access policy is approved; access provisioning and operational execution are not authorized.
9. Freeze the adjudication result and its inventory separately after adjudication and sign-off. Corrections create a new version; do not edit a frozen artifact in place.

### Acceptance evidence

- Reviewer close attestations and final-record selection references, timestamped before comparison.
- Two separate snapshot directories; two inventories; independent verifier attestations; file-set and hash verification results.
- ACL/effective-access test evidence showing reviewer cross-denial, archive write denial, adjudicator denial before gate and access only after the recorded two-freeze gate.
- Access transition log and separate adjudication freeze record.

No operational freeze is authorized now. Operator appointments, archive/ACL method and configuration, inventory protection, backup, retention, access enforcement, and execution of any workflow-specific sign-off sequence remain pending separate written Research Owner approval, authorization and verification under Decisions 25–26 (§1.2.3). Planning Windows 11 Home/NTFS enforcement and verification is approved; configuration and operational tests are not authorized.

## 3. Gate 1 Decision 1 — formal approval and operational prerequisites

The owner approved separating formal approval of the complete Guidelines v2 release from operational prerequisites. The approval date was not recorded here. Apply the following checkpoints:

### Gate 1 Decisions 2A–2C — approved scope and release identification

The owner-approved decisions (approval dates not recorded) are:

1. **Decision 2A — prospective scope:** guideline ID `musique-annotation-guidelines-v2`, dataset `musique-ans` v1.0, and the 20-question `smoke_20` cohort; the complete guideline text, including Appendices A and B; no retrospective reclassification.
2. **Decision 2B — Appendix A convention:** the temporal and qualifier convention exactly as written in Appendix A is approved for prospective use. This is policy approval, not schema or validator enforcement.
3. **Decision 2C — release identification:** ID `musique-annotation-guidelines-v2`, source `docs/research/musique-annotation-guidelines-v2.md`, and complete text including Appendices A and B. Do not invent a release number. No checksum or freeze is claimed or authorized at this stage.

These decisions do not constitute formal v2 approval or operational authorization.

### Formal v2 approval and effective date — complete

- [x] The owner formally approved the exact complete release on 2026-12-06: ID `musique-annotation-guidelines-v2`, source `docs/research/musique-annotation-guidelines-v2.md`, including Appendices A and B, within the approved prospective scope. No release number is assigned.
- [x] The separate prospective effective date is 2026-12-07; neither date is backdated.
- [x] Prospective supersession of `musique_annotation_protocol.md` begins on 2026-12-07. The older protocol remains unchanged, and historical submissions are not retrospectively reclassified.

### Before prospective annotation

- [ ] Complete and verify the preregistration package: crosswalk/alignment rules, final-submission selection, claim keys, reporting template, missing/unmatched handling, and exclusions; do not reopen approved matching rules.
- [ ] Complete and verify role appointments and acceptance, access controls, retention and withdrawal procedures, coverage artifacts, reconciliation responsibilities, and required safeguards.
- [ ] Keep recruitment, candidate-information collection, annotation, ingestion, and experiments separately gated; formal v2 approval alone does not authorize them.

### Before freeze

- [ ] Obtain separate explicit freeze authorization and establish the authorized operator, independent verifier, inventory, and protected preservation.
- [ ] Follow §4 only after formal approval and effective date. Do not calculate or record a checksum before separate freeze authorization.

Formal approval and effectiveness are recorded above. This checklist does not grant operational authorization. Guideline freeze is a separate later decision and remains pending.

## 4. Separate v2 freeze authorization checklist

After formal approval and effective date, but before creating a frozen release:

- [ ] Owner separately authorizes freezing the exact approved release and identifies the freeze operator/verifier.
- [ ] Final source file is confirmed to match the approved version; status and effective date are visible; no unapproved content changes exist.
- [ ] Owner-approved inventory scope and storage/retention controls are ready.
- [ ] Freeze operator creates the release snapshot and inventory; independent verifier validates it; owner records approval of the release freeze.
- [ ] Frozen artifact and inventory are made read-only under verified controls and retained according to approved retention policy.

Do not calculate or record a v2 guideline checksum before this separate authorization. No freeze or checksum is performed by this specification.

## 5. Phase 9 exit checklist

### Governance and annotation integrity

- [x] V2 formally approved and effective-dated; protocol supersession is prospective only.
- [ ] V2 separately frozen under the freeze authorization checklist.
- [ ] Required human roles accepted and independent; controls, audit, backup, identity protection, retention, and sign-off verified.
- [ ] Two independent prospective v2 submissions frozen before sharing; final submissions selected before comparison; historical records remain unchanged.
- [ ] Coordinator crosswalk and per-reviewer reconciliation pass 391 paragraph IDs, 400 distinct question–paragraph pairs, and 20 question plans. Every required unit remains in its original denominator; marking a required unit `excluded` records its status and reason only, does not count as covered or reduce the denominator, and any excluded required unit prevents the 100% gate from passing. Changing this rule requires a separate explicit owner decision.
- [ ] Every accepted evidence span passes 100% exact original source/provenance validation; adjudication and unresolved issues are reported separately.
- [ ] Agreement methodology is operationalized and reports descriptive statistics only for the 20-question pilot; no semantic numerical threshold/CI is introduced.
- [ ] Local workspace validation passes its required structural/provenance/workflow criteria; each Phase 7 query plan and execution request separately passes `AGRAQueryPlan.model_validate` and `AGRAExecutionRequest.model_validate`; these do not substitute for semantic review.

### Phase 9 experimental readiness/results

- [ ] Dataset release/split/licensing, corpus, model/provider, prompts, budgets, metrics, seeds, missing-run/exclusion rules, endpoints, and statistical plan are fixed before relevant held-out inspection.
- [ ] Required Phase 9 baseline/ablation runs have valid artifacts, configurations, raw per-example records, and integrity checks; no synthetic fixture is presented as a benchmark result.
- [ ] Results and analysis report actual denominators, missingness, failures, exclusions, measured costs, and limitations; no unexecuted result is claimed.
- [ ] Owner records Phase 9 closure only after all approved Phase 9 criteria pass.

Phase 9 exit is currently **NO-GO**; human annotation and benchmark experiments remain incomplete.

## 6. Separate E6/E7 gates before any Phase 10 consideration

- [ ] Canonical MuSiQue-Ans development snapshot is imported, published/frozen with exact paragraph/document/chunk spans, reviewed `musique-unknown-origin-v1` policy, Qdrant indexing and reconciled graph projection. The disposable Phase 9.5 snapshot is unpublished/withdrawn and does not satisfy this gate.
- [ ] Every query has a complete externally validated Phase 7 plan bound to the same snapshot. MuSiQue decomposition is not automatically a validated plan.
- [ ] Graph facts and evidence annotations were created independently of hidden answers/support flags; canonical source resolution succeeds; E7 evidence has Phase 6 verification.
- [ ] Genuine paired replay uses one stored source run/candidate pool, positive `candidate_stream_matched`, same snapshot, plan/version, budgets, graph assertion IDs, and candidate evidence references. `snapshot_match`, `budget_match`, and `query_plan_match` are explicitly recorded. Every attempted/excluded pair and reason is retained.
- [ ] Phase 7-to-Phase 8 stored handoff is validated end-to-end on an approved synthetic fixture; current orchestrator limitations are resolved.
- [ ] The experiment-only validation contract and common post-controller Phase 6 stage for E6/E7 are owner-approved in principle (2026-12-03), design only. Before implementation, owner review of the exact contract, independent conformance review, preregistration, and separate implementation authorization are required. Mode A's original Phase 7 status remains `disabled_ablation`; no normal endpoint, relaxed setting, fabricated result, or release from an unverified handoff. See the “Proposed exact contract schemas,” “Validation order and failure states,” and “Independent review and sign-off criteria” sections in `musique_e6_e7_blocker_analysis.md`.
- [ ] Groq model/provider, generation/verifier versions, prompts, temperature, token cap, timeout/retries, seed, budgets, and effective settings are frozen and identical where required across arms. Provider use requires separate authorization; no provider call is made here.
- [ ] Experiment estimand, dataset/split, eligibility, configuration, metrics, and analysis are preregistered; raw per-example outputs, provider metadata, usage/latency, release decisions, and exclusions are retained.

E6/E7 are currently **BLOCKED**. Phase 10 remains blocked until Phase 9 and these separate gates pass and the owner gives separate Phase 10 authorization.

## Remaining owner approvals and operational prerequisites

- Group 1 register data contract §§1.2.1–1.2.2 is approved; do not reopen its fields, identifier profile, unit granularity, state definitions, or 391/400/20 targets. Decision 3C clarifies that Group 2 retention/deletion deferrals concern Group 2 annotation and reconciliation records; candidate-information retention/deletion remains separately governed by B3. Other Group 2 withdrawal items remain as recorded in §1.2.2 and the owner decision record.
- Candidate-information decisions B1–B6 are summarized here. Their status summary was recorded on 2026-12-04; this is not a stated approval date for B3 Decision 6, which was separately approved and whose approval date is unrecorded: B1 storage selection is **DEFERRED** pending evaluation of institutional availability and local safeguards; B2 minimum-access policy is **APPROVED**; B3 minimum-retention principles and three class-specific policies plus Decisions 4–5 are **APPROVED**: identifiable candidate information is retained only while genuinely needed for approved selection/appointment and securely deleted when that purpose ends, subject to institutional requirements and legal holds; genuinely non-identifying coded assessment records are retained only through the research project and its formal verification period, with appropriate access restrictions, then securely disposed of once both are complete according to applicable institutional retention requirements and legal holds and any applicable approved retention schedule, with no indefinite-retention default; identity mappings are kept separately, restricted to the designated identity custodian, and retained only while genuinely necessary for approved selection/appointment before secure deletion subject to institutional requirements and legal holds. Under Decision 4, the selection/appointment purpose is formally ended only after the process is formally closed, any approved review or appeal period has concluded, and applicable institutional retention requirements and legal holds have been considered and take precedence; this definition informs the retention/deletion trigger for identifiable candidate information and identity-mapping records. Decision 6 is approved: before treating relevant selection/appointment, research, or formal-verification periods as complete for retention/deletion purposes, require a documented closure attestation by the responsible authorized role, supported by dated evidence; evidence and records must be independently reviewable, and deletion must not be initiated solely on informal judgment. The responsible role is not appointed here. Operational attestation/review procedures, evidence of period completion, secure-disposal procedures and verification, other record-class rules, legal-hold implementation, backup handling, and any applicable schedule details remain pending. B4 consent/withdrawal principles are **APPROVED** while the information sheet and detailed/post-appointment procedures remain pending; B5 is **OWNER-ATTESTED — WRITTEN DETERMINATION HELD PRIVATELY**. The owner attests that the relevant college authority granted institutional permission and that written evidence exists; confidential signed evidence is not stored in or disclosed through the repository, and independent evidence verification is not represented. B6 authorizes preparation of a detailed safeguard implementation plan only. No collection, recruitment, outreach, processing, deletion, appointments, access provisioning, or technical implementation is authorized. This candidate-information storage deferral does not reopen the separately deferred archive destination.
- Group 3 access boundaries, including Decision 3E's archive operator/verifier separation, verifier scope/report contents, owner closure authority, and proposed sign-off sequence have been approved as policy or in principle. Their implementation, role assignments/acceptance, access enforcement, archive controls, inventory protection, and operational sign-off remain unapproved or unauthorized. Windows 11 Home/NTFS access enforcement and verification may be planned only.
- Formal v2 approval and effective date are recorded; separate freeze authorization remains pending.
- Resolve any remaining security implementation choices and role acceptance under the owner package; no person is appointed or access provisioned.
- Owner approved in principle (2026-12-03) the common post-controller Phase 6 stage and the experiment-only validation contract for both arms. Still resolve owner review of the exact contract, estimand, pair denominator, and non-release handling; independently review and preregister; implementation/execution require separate authorization.
