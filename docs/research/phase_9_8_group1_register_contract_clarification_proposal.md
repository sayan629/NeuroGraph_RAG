# Phase 9.8 — Group 1 Register Contract Clarification Proposal

**Status:** FORMALLY OWNER-APPROVED — GROUP 1 DOCUMENTATION CONTRACT (2026-12-20)  
**Scope:** Documentation clarification only for the approved Group 1 reconciliation-register contract  
**Authority:** This proposal does not amend the owner decision record or readiness specification.

## Purpose and boundary

The owner approved the Group 1 register data contract on 2026-12-03. The readiness specification identified implementation-readiness ambiguities: the exact representation of manifest references, legal transitions for reviewer-specific unit states, and how sign-off records are represented within the three-ledger structure. Owner Decisions 1–5 resolve the manifest-reference representation. Group 1 Clarification Owner Decisions 6 and 7 establish the initial reviewer states and approve the specified transition paths. Decision 8 approves sign-off record placement only, Decision 9 approves target linkage, Decision 10 approves the `scope` representation, Decision 11 approves the `evidence_refs` rules, Decision 12 approves sign-off event ordering, and Decision 13 defines signatory authority boundaries. Decision 14 clarifies the independent sequence domains. Decisions 15 and 16 approve only the additional `missing` → `duplicate` and `missing` → `unmatched` paths, respectively. Decision 17 approves only the additional `duplicate` → `missing` path. Decision 18 approves only the additional `duplicate` → `unmatched` path. Decision 19 approves only the additional `unmatched` → `missing` path. Decision 20 approves only the additional `unmatched` → `duplicate` path. Decision 21 approves only the additional `missing` → `excluded` path. Decision 22 approves the ten remaining transition pairs subject to its evidence conditions. Decision 23 establishes Research Owner register-record selection authority only. Decision 24 separates selection from finalization and prohibits a selected final record from remaining `draft`. Decision 25 establishes appointment requirements only. Decision 26 requires separately approved workflow-specific sign-off sequences; actual appointments, authorization evidence and operational sequences remain unresolved.

This document records the approved Group 1 contract and its formally approved documentation clarifications. Operational prerequisites remain separate. It does not select or create a register, define a runtime schema, or authorize implementation, storage configuration, annotation, reconciliation, adjudication, freeze, or any other operational activity. Do not generate identifiers or entries under this proposal.

## Existing owner-approved requirements

The following requirements are already approved and are not reopened here:

- A versioned supplemental bundle has a manifest and three logical JSONL ledgers. The cohort is `musique-ans` v1.0, `smoke_20`; fixed per-reviewer targets are 391 paragraph IDs, 400 distinct question–paragraph pairs, and 20 question plans.
- The 2026-12-03 owner-approved Group 1 decision remains authoritative. Its approved manifest field names, bundle versioning, UUIDv5 identifier profile, unit granularity, entry types, state names and meanings, coverage rules, validation rules, provenance/event/sign-off fields, and explicitly enumerated entry-state transitions are not reopened by this proposal. The subsequent Reviewer A/B unit-state paths are addressed separately by Group 1 Clarification Owner Decision 7 below.
- Appendix B's approved rule to select one reviewer-designated final submission per task before comparison remains unchanged. It selects the submission used for comparison. Decision 23 separately assigns final register-record selection authority to the Research Owner; reviewer-designated submissions are supporting inputs, not automatic selections. Decision 24 requires a selected final record not to remain `draft`; selection and finalization are separate actions.
- Existing annotation IDs and frozen reviewer records must never be regenerated or overwritten. Corrections use traceable new entries or bundle versions. Versioning and workflow-level append-only behavior do not provide cryptographic tamper protection.
- Storage, custody, access enforcement, appointments, verifier arrangements, operational sign-off, Group 2 withdrawal/retention procedures, and related operational prerequisites remain separate and pending or deferred.

**Sources:** [`phase_9_8_owner_decision_record.md` §Group 1](phase_9_8_owner_decision_record.md#group-1--detailed-reconciliation-register-data-contract-approved--2026-12-03); [`phase_9_8_readiness_specifications.md` §§1.2–1.2.2](phase_9_8_readiness_specifications.md#12-approved-group-1-artifact-contract-and-operational-status).

## Clarification 1 — Manifest reference representations

### Owner Decision 1 — General reference convention (approved 2026-12-11)

The owner approved these general conventions for manifest references that require multiple components:

- Use structured JSON objects where a manifest reference requires multiple components.
- Represent repository-relative paths with forward slashes.
- This decision adds no fields, identifiers, release numbers, hashes, or checksum requirements.

This approval settles the general convention only. Owner Decisions 2–5 below specify the three field representations and their constraints. Clarification 1 is resolved after the consistency checks recorded below. Decision 27 formally approves the consolidated documentation contract. Clarification 3's operational questions and prerequisites remain pending.

### Owner Decision 2 — `guideline_release_ref` representation (approved 2026-12-11)

The owner approved `guideline_release_ref` as a single repository-relative path string with the exact value `docs/research/musique-annotation-guidelines-v2.md`. It identifies the approved guideline source document, not a frozen package or cryptographic integrity record. This decision adds no fields, identifiers, release numbers, hashes, or checksum requirements, and does not authorize guideline freeze or operational activity.

### Owner Decision 3 — `input_manifest_refs` representation (approved 2026-12-14)

The owner approved `input_manifest_refs` as an array of structured objects. Each object contains `manifest_ref` and `inventory_ref`, both required repository-relative path strings, pairing an approved input manifest with its existing inventory. No reviewer identity binding is used. Any example paths are placeholders; do not invent actual artifact paths. This decision adds no additional top-level fields, hashes, or checksum requirements.

### Owner Decision 4 — `freeze_attestation_refs` representation (approved 2026-12-14)

The owner approved `freeze_attestation_refs` as an array containing exactly two structured objects. Each object contains `reviewer`, whose value is exactly `reviewer_a` or `reviewer_b`, and a required `attestation_ref` repository-relative path string. Each reference identifies that reviewer's verified freeze attestation, and both reviewer bindings are mandatory. Any example paths are placeholders, not existing artifacts. These are future operational artifacts; this decision does not authorize creating attestations, freezing submissions, or performing verification.

### Approved baseline

The manifest field names and stated values/versioning are approved. These include `guideline_id`, `guideline_release_ref`, `input_manifest_refs`, reviewer snapshot IDs, `freeze_attestation_refs`, expected counts, timestamps, and creator pseudonym. The contract states that input references point to approved input manifests and their existing inventories, and that the two freeze references identify verified freeze records. No real names or identity mappings belong in the manifest.

Structured JSON objects for multi-component references and forward slashes in repository-relative paths are approved general conventions under Owner Decision 1. Owner Decision 2 fixes `guideline_release_ref` as the single path string stated above. Owner Decisions 3 and 5 fix the item structure, required paths, cardinality, nullability, uniqueness, and pairing rules for `input_manifest_refs`. Owner Decision 4 fixes the structure and reviewer bindings for `freeze_attestation_refs`.

**Source:** readiness specification §1.2.1, `bundle_manifest.json` field list.

### Resolution and consistency status

Owner Decision 5 below resolves the array cardinality, nullability, uniqueness, and one-to-one pairing rules for `input_manifest_refs`. Exact artifact paths are not specified here and must not be invented. This proposal adds no top-level field and assigns no meaning beyond the approved reference contract.

The representation now agrees with readiness specification §1.2.1, which requires references to approved input manifests and their existing inventories, and with the owner-approved Group 1 contract. The detailed constraints in Owner Decisions 3 and 5 refine that reference contract without conflicting with it. Clarification 1 is resolved as a documentation clarification only; no schema or workflow is implemented and no operational activity is authorized.

### Owner Decision 5 — `input_manifest_refs` array constraints (approved 2026-12-14)

For `input_manifest_refs`, the owner approved these exact rules:

1. It is a required, non-null JSON array with at least one entry and no fixed maximum.
2. Each entry contains required, non-empty `manifest_ref` and `inventory_ref` repository-relative path strings.
3. Each pair links one approved input manifest to its corresponding existing inventory; pairing is one-to-one.
4. Every manifest path is unique across the array, and every inventory path is unique across the array.
5. No additional top-level fields, identifiers, hashes, or checksum requirements are added.

### Approved representations and Clarification 1 consistency record

The `guideline_release_ref`, `input_manifest_refs`, and `freeze_attestation_refs` rows record Owner Decisions 2, 3–5, and 4, respectively. All three field representations and stated constraints are specified. Example paths are placeholders, not actual artifact paths.

| Existing manifest field | Approved contract requires | Approved JSON representation | Cardinality, nullability, uniqueness, and binding | Referenced-artifact status |
|---|---|---|---|---|
| `guideline_release_ref` | A single repository-relative path string with exact value `docs/research/musique-annotation-guidelines-v2.md`; it identifies the approved source document, not a frozen package or cryptographic integrity record. | Approved: one JSON string containing the exact path. | Single value; forward-slash path convention applies. No additional reviewer binding, identifier, release number, hash, or checksum requirement is introduced. | The guideline document exists and its formal approval/effective dates are recorded. It is not frozen.
| `input_manifest_refs` | References to approved input manifests and their corresponding existing inventories. | **Approved by Owner Decisions 3 and 5:** required, non-null JSON array with at least one entry and no fixed maximum. Each structured object contains required, non-empty `manifest_ref` and `inventory_ref` repository-relative path strings. Each pair links one approved manifest to its corresponding existing inventory, one-to-one. No reviewer identity binding. No additional top-level fields, identifiers, hashes, or checksum requirements. | Array is non-null and non-empty; no fixed maximum. Each path is required and non-empty. Manifest paths are unique across entries; inventory paths are unique across entries. Pairing is one-to-one. | The referenced artifact classes are existing approved input manifests and inventories. Exact paths are not specified here; do not invent them. This decision creates no artifacts.
| `freeze_attestation_refs` | Two references to verified reviewer freeze records. | **Approved by Owner Decision 4:** an array of exactly two structured objects, each containing `reviewer` (`reviewer_a` or `reviewer_b`) and required `attestation_ref` (repository-relative path string). Example paths are placeholders, not existing artifacts. | Exactly two objects; both reviewer bindings are mandatory and explicit. Each `attestation_ref` is required and uses the approved forward-slash path convention. The contract does not authorize references to attestations before the corresponding verified records exist. | These are future operational artifacts: the readiness specification says no submission has been frozen. No freeze attestation, inventory, or verification is created or authorized by this decision.

**Consistency check passed:** The three representations above were checked against readiness specification §1.2.1 and the owner-approved Group 1 contract. The readiness specification requires references to approved input manifests and their existing inventories; the approved path-pair representation is consistent with that requirement. Clarification 1 is resolved as a documentation clarification only. No schema or workflow is implemented and no operational activity is authorized.

No further owner decision is required for Clarification 1. This resolution does not approve the overall proposal, implement a schema, create references or artifacts, or authorize operational activity.

## Clarification 2 — Reviewer-specific unit-state transitions

### Approved baseline

Each required unit has separate Reviewer A and Reviewer B states. The 2026-12-03 owner-approved unit-state values are `pending`, `covered`, `missing`, `duplicate`, `unmatched`, and `excluded`; their meanings and coverage effects remain approved as stated in §1.2.1 and Decision 3B. The expressly listed entry-state transitions are also approved and remain unchanged. An excluded required unit remains in the denominator, does not count as covered, and prevents the 100% coverage gate from passing.

**Group 1 Clarification Owner Decision 6 — approved 2026-12-14:** When each register unit is created, `reviewer_a_state` initializes to `pending` and `reviewer_b_state` initializes to `pending`. The fields remain independent and reviewer-specific. Apply this initial-state rule to every newly created register unit. This is the initial-state approval; it does not approve any subsequent transition.

**Sources:** readiness specification §1.2.1, unit-state fields and meanings; §1.2.1, disagreement-entry state definitions; §1.2.2, coverage rules.

### Gap

Group 1 Clarification Owner Decision 6 establishes the initial value for both reviewer fields. Group 1 Clarification Owner Decision 7 records the approved paths and the paths requiring separate decisions below. The six approved names, meanings, coverage rules, and explicitly listed entry-state transitions remain unchanged. Separately, the partial Group 2 withdrawal decision leaves the representation of withdrawn records in coverage and downstream analyses unresolved.

### Transition contract — Group 1 Clarification Owner Decision 7

**Approved 2026-12-20.** Decision 7 approved eight permitted paths in the 36-cell matrix, their evidence requirements, prohibited paths, reviewer-specific binding, event details and prior-bundle linkage. The matrix below also records the paths approved by Decisions 15–22. Decision 6 establishes `pending` on creation. Decision 22 resolves the ten formerly separate-decision cells subject to its conditions.

| Current → next | `pending` | `covered` | `missing` | `duplicate` | `unmatched` | `excluded` |
|---|---|---|---|---|---|---|
| `pending` | Prohibited | Permitted | Permitted | Permitted | Permitted | Permitted |
| `covered` | Prohibited | Prohibited | Permitted | Permitted | Permitted | Permitted |
| `missing` | Prohibited | Permitted | Prohibited | Permitted | Permitted | Permitted |
| `duplicate` | Prohibited | Permitted | Permitted | Prohibited | Permitted | Permitted |
| `unmatched` | Prohibited | Permitted | Permitted | Permitted | Prohibited | Permitted |
| `excluded` | Prohibited | Permitted | Permitted | Permitted | Permitted | Prohibited |

“Permitted” identifies an approved path subject to the evidence and history rules below. “Prohibited” identifies a prohibited state-change event. “Separate decision” means a path requires a separate owner decision. No cells retain that label after Decision 22. Remaining in the same state is valid. A self-transition is not an authorized state-change event, and no `state_changed` event is emitted when the state remains unchanged. The diagonal cells prohibit the event and leave the state unchanged.

### Approved evidence for permitted paths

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

### Group 1 Clarification Owner Decision 15 — `missing` to `duplicate` (approved 2026-12-20)

This decision approves only `missing` → `duplicate` for each reviewer independently. Subsequent review must establish the duplicate using existing evidence and provenance rules. Record the change through the existing `state_changed` mechanism and preserve the previous state and prior bundle versions. The coverage denominator remains unchanged and `duplicate` does not count as covered. No other unresolved transition is approved or inferred.

This is a documentation decision only. It authorizes no runtime transition execution, annotation or operational work.

### Group 1 Clarification Owner Decision 18 — `duplicate` to `unmatched` (approved 2026-12-20)

This decision approves only `duplicate` → `unmatched` for each reviewer independently. Subsequent review must establish that the duplicate classification was incorrect and the unit cannot be matched to the intended source or target. Existing evidence and provenance rules must support the correction. Record the change through the existing `state_changed` mechanism and preserve the previous state and prior bundle versions. The coverage denominator remains unchanged and `unmatched` does not count as covered. No other unresolved transition is approved or inferred.

This is a documentation decision only. It authorizes no runtime transition execution, annotation or operational work.

### Group 1 Clarification Owner Decision 17 — `duplicate` to `missing` (approved 2026-12-20)

This decision approves only `duplicate` → `missing` for each reviewer independently. Subsequent review must establish that the previous duplicate classification was incorrect and the unit is actually missing. Existing evidence and provenance rules must support the correction. Record the change through the existing `state_changed` mechanism and preserve the previous state and prior bundle versions. The coverage denominator remains unchanged and `missing` does not count as covered. No other unresolved transition is approved or inferred.

This is a documentation decision only. It authorizes no runtime transition execution, annotation or operational work.

### Group 1 Clarification Owner Decision 16 — `missing` to `unmatched` (approved 2026-12-20)

This decision approves only `missing` → `unmatched` for each reviewer independently. Subsequent assessment must establish that the unit cannot be matched to the intended source or target, supported by existing evidence and provenance rules. Record the change through the existing `state_changed` mechanism and preserve the previous state and prior bundle versions. The coverage denominator remains unchanged and `unmatched` does not count as covered. No other unresolved transition is approved or inferred.

This is a documentation decision only. It authorizes no runtime transition execution, annotation or operational work.

### Group 1 Clarification Owner Decision 19 — `unmatched` to `missing` (approved 2026-12-20)

This decision approves only `unmatched` → `missing` for each reviewer independently. Subsequent review must establish that the unmatched classification was incorrect and the unit is actually missing. Existing evidence and provenance rules must support the correction. Record the change through the existing `state_changed` mechanism and preserve the previous state and prior bundle versions. The coverage denominator remains unchanged and `missing` does not count as covered. No other unresolved transition is approved or inferred.

This is a documentation decision only. It authorizes no runtime transition execution, annotation or operational work.

### Group 1 Clarification Owner Decision 20 — `unmatched` to `duplicate` (approved 2026-12-20)

This decision approves only `unmatched` → `duplicate` for each reviewer independently. Subsequent review must establish that the unmatched classification was incorrect and the unit is actually a duplicate. Existing evidence and provenance rules must support the correction. Record the change through the existing `state_changed` mechanism and preserve the previous state and prior bundle versions. The coverage denominator remains unchanged and `duplicate` does not count as covered. No other unresolved transition is approved or inferred.

This is a documentation decision only. It authorizes no runtime transition execution, annotation or operational work.

### Group 1 Clarification Owner Decision 21 — `missing` to `excluded` (approved 2026-12-20)

This decision approves only `missing` → `excluded` for each reviewer independently. Existing evidence must establish that the unit meets the already-defined exclusion criteria. Existing evidence and provenance rules must support the exclusion. Record the change through the existing `state_changed` mechanism and preserve the previous state and prior bundle versions. The unit remains in the original coverage denominator. `excluded` does not count as covered and continues to block the 100% coverage gate. No other unresolved transition is approved or inferred.

This is a documentation decision only. It authorizes no runtime transition execution, annotation or operational work.

### Group 1 Clarification Owner Decision 22 — Remaining reviewer unit-state paths (approved 2026-12-20)

The owner approved exactly these ten transitions independently for Reviewer A and Reviewer B.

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

This is a documentation decision only. It authorizes no runtime transition execution, annotation, ingestion or operational work.

### Approved event and version requirements

For each permitted path, record a `state_changed` event for the affected `unit_id` with the approved event fields, including `bundle_id`, `event_id`, `sequence`, `previous_state`, `new_state`, `actor_pseudonym`, `actor_role`, `occurred_at`, `reason`, `source_record_ids`, `result_record_id`, and `supersedes_event_id` as applicable. Set `previous_state` and `new_state` to the current and next states shown in the relevant evidence-table row or, for Decision 22 paths, in its separate transition list. Apply the corresponding evidence requirements, including Decision 22's conditions where applicable. Use the next valid sequence for the unit. The reason must identify the affected reviewer field and the evidence for the change. Record the applicable source record IDs and the result record ID when there is a single applicable result. An absent record cannot supply a record ID.

Bind the change to the corresponding reviewer’s frozen snapshot and record references. Check author pseudonym, dataset/version, unit membership and provenance as required by §1.2.2. For `missing`, record the checked snapshot and absence finding in the reason without fabricating a record reference. For `unmatched`, retain evidence of the binding failure through the applicable register references. A failed binding cannot be represented as a valid unit record reference.

Keep the other reviewer’s state and references independent. A change for one reviewer cannot establish coverage for the other. Decision 23 assigns final register-record selection authority to the Research Owner. Decision 24 requires a selected final record not to remain `draft` and separates selection from finalization. This policy does not authorize operational selection or finalization.

Preserve prior bundle projections and events. A change to a saved projection uses a new bundle version with a new `bundle_id` and `supersedes_bundle_id` pointing to the prior bundle. Link the event history using `supersedes_event_id` where applicable and retain the earlier projection and its evidence. Preserve frozen reviewer records and snapshots unchanged. The event convention supplies no cryptographic tamper protection.

### Reopening, exclusions and withdrawal

Remaining in the same state is valid and emits no `state_changed` event. A genuine observation can use an existing event type only when its own conditions are met. Direct resets to `pending` are prohibited. Decision 22 approves the specified paths out of `covered` and `excluded` subject to its evidence conditions and traceable correction in a new bundle version.

Decision 3B continues to require every unit in its original denominator. An excluded unit remains uncovered and blocks the 100% gate. Decision 22 does not change this rule.

`withdrawn` appears in the disagreement-entry state contract. The wording in §1.2.1 near the unit-state definitions leaves its scope ambiguous. This proposal adds no seventh unit state and defines no withdrawal transition. Group 2 withdrawal representation, coverage effects and downstream analysis handling remain deferred.

**Remaining decisions:** The matrix has no remaining “Separate decision” cells after Decision 22. Group 2 withdrawal decisions and operational signatory questions remain deferred or pending. The approved initial state, six state meanings, entry-state transitions and Decision 3B rules remain in force.

## Clarification 3 — Sign-off record placement and linkage

### Approved baseline

The contract approves three logical JSONL ledgers, identifies `register_events.jsonl`, lists `signoff_recorded` as an event type, and separately specifies approved sign-off fields: `signoff_id`, `bundle_id`, role, signer pseudonym, scope, decision, timestamp, evidence references, and notes. Decision 26 defines the sequence approval requirements. Workflow-specific operational sequences and named signatories remain pending.

**Source:** readiness specification §1.2.1, `register_events.jsonl` and sign-off rows.

### Group 1 Clarification Owner Decision 8 — Sign-off record placement (approved 2026-12-20)

Each sign-off is represented as a `signoff_recorded` record variant inside the existing `register_events.jsonl`. The approved three-ledger structure is preserved. No fourth ledger or separate sign-off file is created. All previously approved sign-off field names and meanings remain unchanged. This decision approves record placement only.

### Group 1 Clarification Owner Decision 9 — Sign-off target linkage (approved 2026-12-20)

1. Entry-level sign-off references the existing `entry_id`.
2. Unit-level sign-off references the existing `unit_id`.
3. Bundle-level sign-off references `bundle_id` only.
4. Bundle-level sign-offs must not fabricate an `entry_id` or `unit_id`.
5. Bundle-level `signoff_recorded` events are an explicit exception to the general event requirement for `entry_id` or `unit_id`.
6. Each sign-off has its own `event_id` and `signoff_id`, both within the corresponding `bundle_id`.
7. This decision adds no new fields or identifiers.

### Group 1 Clarification Owner Decision 10 — Sign-off scope representation (approved 2026-12-20)

The existing sign-off `scope` field must be a structured JSON object with exactly one scope level and its corresponding existing identifier.

| Scope | Illustrative placeholder object |
|---|---|
| Entry | `{"level":"entry","entry_id":"<existing entry identifier>"}` |
| Unit | `{"level":"unit","unit_id":"<existing unit identifier>"}` |
| Bundle | `{"level":"bundle","bundle_id":"<existing bundle identifier>"}` |

These examples are placeholders, not actual IDs. Do not include unrelated target identifiers or introduce new top-level sign-off fields or identifiers. Decision 9's target-linkage rules remain in force.

### Group 1 Clarification Owner Decision 11 — Sign-off evidence references (approved 2026-12-20)

1. The existing `evidence_refs` field is an array of repository-relative path strings.
2. Each path must point to an existing, resolvable evidence artifact.
3. Each referenced artifact must be relevant to the declared sign-off scope.
4. Preserve reviewer-snapshot and bundle provenance where applicable.
5. Do not introduce hashes, checksums or new identifiers.

This decision does not create evidence artifacts or authorize inference of missing paths or operational sign-off.

### Group 1 Clarification Owner Decision 12 — Sign-off event sequencing (approved 2026-12-20)

1. Each `signoff_recorded` event represents exactly one sign-off.
2. Each event carries its own `event_id` and `signoff_id`.
3. Events use the existing `sequence` field within the corresponding bundle's event history.
4. Sequence values must be strictly increasing and must not be reused within a bundle.
5. Multiple sign-offs are appended as separate events.
6. Existing events must never be overwritten or reordered.
7. These rules define record ordering only. They do not establish operational approval order or signatory authority.

### Group 1 Clarification Owner Decision 13 — Operational signatory authority boundaries (approved 2026-12-20)

1. The Research Owner retains formal record and package acceptance authority.
2. An adjudicator may provide adjudication-related sign-off only within separately authorized responsibilities.
3. Reviewer sign-offs are limited to each reviewer's respective responsibilities.
4. No person receives signatory authority merely because their role appears in the register.
5. Actual appointments, named signatories and authorization evidence require separate approval and documentation before operational sign-offs.

This decision defines authority boundaries only. It appoints no signatory and authorizes no sign-off operations. No authorization evidence or operational sign-off records are created by this proposal.

### Group 1 Clarification Owner Decision 14 — Independent event sequence domains (approved 2026-12-20)

1. Preserve the original sequence scope and uniqueness rules for existing register events associated with `entry_id` or `unit_id`.
2. Apply Decision 12's strictly increasing, non-reused sequence rule across the entire `bundle_id` for `signoff_recorded` events.
3. The two sequence domains are independent, including when ordinary register events and sign-off events are interleaved.
4. Do not reset or renumber existing entry/unit event sequences.
5. Preserve append-only history. Never overwrite or reorder existing events.
6. Use only the existing `sequence` field and existing target identifiers. No new fields or identifiers are added.

Readiness specification §1.2.1 defines sequence uniqueness within the entry or unit. Decision 12's bundle-wide ordering applies to `signoff_recorded` events in their independent domain, leaving the original entry/unit sequence rules intact. Decision 9's bundle-only target exception remains in force. The authoritative readiness specification has not been amended by this proposal.

### Group 1 Clarification Owner Decision 23 — Register-record selection authority (approved 2026-12-20)

1. The Research Owner has final authority to select the register's final record.
2. Reviewer-designated final submissions are supporting inputs and do not automatically become the selected register record.
3. Adjudicator recommendations may inform selection but do not replace Research Owner authority.
4. Selection must be supported by existing review and provenance records.
5. Selection authority does not independently authorize operational sign-off or extend package-acceptance authority beyond previously approved governance boundaries.

This decision records policy only. No operational selection or sign-off is authorized.

### Group 1 Clarification Owner Decision 24 — Selection and finalization (approved 2026-12-20)

1. A selected final register record must not remain in `draft` state.
2. Selection and finalization are separate actions.
3. Finalization requires existing evidence, provenance and review requirements to be satisfied.
4. Selecting a record does not automatically finalize it.
5. Only the Research Owner can authorize final selection and finalization under the approved authority boundaries.
6. This documentation decision does not authorize operational finalization or runtime changes.

No actual selection, finalization or sign-off is authorized by this policy.

- Actual signatories, appointments and authorization evidence remain unresolved. Operational sequences require separate written approval per authorized workflow under Decision 26. Decisions 13 and 25 do not infer authority from role labels.

No sign-off event, appointment record or authorization evidence is created by this proposal. Placement, target-linkage, scope, evidence-reference, event-ordering and authority-boundary approvals do not appoint signatories or authorize operational sign-off.

### Group 1 Clarification Owner Decision 25 — Operational signatory appointments (approved 2026-12-20)

1. No reviewer, adjudicator or other person is automatically appointed as a signatory.
2. Named appointments require separate written Research Owner approval.
3. Each appointment must document the person's identity, assigned role, authorized scope and authorization evidence.
4. Operational sign-offs cannot begin until appointments and authorization evidence are verified.
5. This decision does not create appointments or authorize operational sign-offs.

Actual appointments and authorization evidence remain unresolved. No appointment records, authorization evidence or sign-offs are created here.

### Group 1 Clarification Owner Decision 26 — Operational sign-off sequencing (approved 2026-12-20)

1. No universal operational sign-off order is assumed.
2. The required signatory sequence must be documented separately for each authorized workflow.
3. The Research Owner must approve the sequence in writing before operational sign-offs begin.
4. Each sequence must identify required roles, approval order, dependencies and evidence requirements.
5. Reviewer and adjudicator responsibilities must remain within their approved authority boundaries.
6. This decision does not authorize operational sign-offs.

No workflow-specific sequence, appointment, authorization evidence or operational sign-off is created by this decision.

### Group 1 Clarification Owner Decision 27 — Formal Approval of the Complete Group 1 Clarification Proposal (2026-12-20)

The Research Owner formally approves the complete Group 1 clarification proposal, incorporating Owner Decisions 1–26 and the corrected evidence cross-reference.

1. This is formal approval of the consolidated Group 1 documentation contract.
2. It does not authorize runtime implementation or schema changes.
3. It does not authorize reviewer annotation, ingestion or candidate-information collection.
4. It does not authorize operational sign-offs or create signatory appointments.
5. It does not constitute Phase 9.8 closure.
6. It does not authorize Phase 10 execution.
7. Operational prerequisites and deferred Group 2 matters remain subject to their separate approval and evidence requirements.

The owner decision record, readiness specification and execution tracker have not been amended by this approval. Their reconciliation requires separate authorization.

## Owner approval checklist

- [x] Approve the general convention: structured JSON objects where references require multiple components, and repository-relative paths with forward slashes (Owner Decision 1, 2026-12-11). This adds no fields, identifiers, release numbers, hashes, or checksum requirements.
- [x] Approve `guideline_release_ref` as the single repository-relative path string `docs/research/musique-annotation-guidelines-v2.md` (Owner Decision 2, 2026-12-11). It identifies the approved source document, not a frozen package or integrity record; it adds no fields, identifiers, release numbers, hashes, or checksum requirements and authorizes no freeze or operations.
- [x] Approve `input_manifest_refs` as an array of structured objects containing required `manifest_ref` and `inventory_ref` repository-relative path strings, pairing each approved input manifest with its existing inventory, with no reviewer identity binding (Owner Decision 3, 2026-12-14). Example paths are placeholders; this adds no top-level fields, hashes, or checksum requirements.
- [x] Approve `freeze_attestation_refs` as exactly two structured objects, one bound to `reviewer_a` and one to `reviewer_b`, each with a required repository-relative `attestation_ref` (Owner Decision 4, 2026-12-14). Example paths are placeholders. This authorizes no attestation creation, submission freeze, or verification.
- [x] Approve `input_manifest_refs` constraints: required non-null array, at least one entry with no fixed maximum, required non-empty path strings, unique manifest paths, unique inventory paths, and one-to-one pairing (Owner Decision 5, 2026-12-14). No fields, identifiers, hashes, or checksum requirements are added.
- [x] Complete documentation consistency checks for Clarification 1 against readiness specification §1.2.1 and the approved Group 1 contract. Clarification 1 is resolved as documentation only; no implementation or operational activity is authorized.
- [x] Approve both reviewer unit-state fields initializing to `pending` on each newly created register unit, independently and reviewer-specifically (Group 1 Clarification Owner Decision 6, 2026-12-14). This initial-state rule approves no subsequent transition.
- [x] Approve the 36-cell Reviewer A/B unit-state matrix, its eight permitted paths and evidence, prohibited paths, reviewer-specific binding, `state_changed` details and prior-bundle linkage (Group 1 Clarification Owner Decision 7, 2026-12-20). An unchanged state emits no `state_changed` event.
- [x] Approve the ten formerly separate-decision paths listed in Group 1 Clarification Owner Decision 22, 2026-12-20, independently for each reviewer, with existing evidence and provenance, `state_changed` recording and prior-bundle preservation. The denominator and 100% gate remain unchanged. Paths out of `excluded` require evidence that the exclusion was incorrect or no longer applicable and the destination is supported. `excluded` → `covered` must meet existing coverage requirements.
- [x] Approve sign-off placement as a `signoff_recorded` record variant in `register_events.jsonl`, preserving the three-ledger structure and approved sign-off fields (Group 1 Clarification Owner Decision 8, 2026-12-20). Placement only is approved.
- [x] Approve sign-off target linkage to existing `entry_id`, `unit_id` or `bundle_id`, including the bundle-level exception and distinct `event_id` and `signoff_id` within the bundle (Group 1 Clarification Owner Decision 9, 2026-12-20). No new fields or identifiers are added.
- [x] Approve the structured `scope` object with one `level` and the corresponding existing `entry_id`, `unit_id` or `bundle_id` (Group 1 Clarification Owner Decision 10, 2026-12-20). No unrelated target identifiers or new top-level sign-off fields or identifiers are added.
- [x] Approve `evidence_refs` as repository-relative paths to existing, resolvable artifacts relevant to the declared scope, preserving reviewer-snapshot and bundle provenance where applicable (Group 1 Clarification Owner Decision 11, 2026-12-20). No hashes, checksums or new identifiers are introduced.
- [x] Approve one `signoff_recorded` event per sign-off, with its own `event_id` and `signoff_id`, using strictly increasing, non-reused `sequence` values within the bundle and preserving existing events without overwriting or reordering (Group 1 Clarification Owner Decision 12, 2026-12-20). This defines record ordering only.
- [x] Approve signatory authority boundaries for the Research Owner, adjudicator and reviewers without inferring authority from role labels (Group 1 Clarification Owner Decision 13, 2026-12-20). This grants no operational sign-off authorization.
- [x] Preserve entry/unit sequence rules independently of strictly increasing, non-reused bundle-wide `signoff_recorded` sequences, including interleaved events (Group 1 Clarification Owner Decision 14, 2026-12-20). No existing sequences are reset, renumbered, overwritten or reordered.
- [x] Approve only `missing` → `duplicate` independently for each reviewer, subject to subsequent duplicate evidence and provenance, `state_changed` recording and prior-bundle preservation (Group 1 Clarification Owner Decision 15, 2026-12-20). The denominator is unchanged and `duplicate` is not covered.
- [x] Approve only `missing` → `unmatched` independently for each reviewer, subject to subsequent source/target matching assessment, evidence and provenance, `state_changed` recording and prior-bundle preservation (Group 1 Clarification Owner Decision 16, 2026-12-20). The denominator is unchanged and `unmatched` is not covered.
- [x] Approve only `duplicate` → `missing` independently for each reviewer, subject to subsequent review establishing the incorrect duplicate classification and actual absence, evidence and provenance, `state_changed` recording and prior-bundle preservation (Group 1 Clarification Owner Decision 17, 2026-12-20). The denominator is unchanged and `missing` is not covered.
- [x] Approve only `duplicate` → `unmatched` independently for each reviewer, subject to subsequent review establishing the incorrect duplicate classification and failed source/target match, evidence and provenance, `state_changed` recording and prior-bundle preservation (Group 1 Clarification Owner Decision 18, 2026-12-20). The denominator is unchanged and `unmatched` is not covered.
- [x] Approve only `unmatched` → `missing` independently for each reviewer, subject to subsequent review establishing the incorrect unmatched classification and actual absence, evidence and provenance, `state_changed` recording and prior-bundle preservation (Group 1 Clarification Owner Decision 19, 2026-12-20). The denominator is unchanged and `missing` is not covered.
- [x] Approve only `unmatched` → `duplicate` independently for each reviewer, subject to subsequent review establishing the incorrect unmatched classification and actual duplication, evidence and provenance, `state_changed` recording and prior-bundle preservation (Group 1 Clarification Owner Decision 20, 2026-12-20). The denominator is unchanged and `duplicate` is not covered.
- [x] Approve only `missing` → `excluded` independently for each reviewer when existing evidence and provenance establish the already-defined exclusion criteria, with `state_changed` recording and prior-bundle preservation (Group 1 Clarification Owner Decision 21, 2026-12-20). The original denominator remains unchanged and `excluded` is uncovered and blocks the 100% gate.
- [x] Approve Research Owner register-record selection authority, supported by existing review and provenance records, with reviewer submissions as inputs and adjudicator recommendations advisory (Group 1 Clarification Owner Decision 23, 2026-12-20). This grants no operational sign-off or additional package-acceptance authority.
- [x] Approve the separation of selection and finalization and the requirement that a selected final register record not remain `draft`, with existing evidence, provenance and review requirements and Research Owner authorization boundaries (Group 1 Clarification Owner Decision 24, 2026-12-20). Selection does not automatically finalize a record. No operational finalization or runtime changes are authorized.
- [x] Approve the separate written Research Owner appointment requirement, appointment documentation and verification before operational sign-offs (Group 1 Clarification Owner Decision 25, 2026-12-20). No one is appointed and no operational sign-offs are authorized.
- [x] Approve workflow-specific sequence documentation and written Research Owner approval before operational sign-offs, with required roles, order, dependencies and evidence requirements within approved authority boundaries (Group 1 Clarification Owner Decision 26, 2026-12-20). No universal order or operational sign-off is authorized.
- [ ] Obtain separate approval and documentation for actual appointments, named signatories, authorization evidence and each authorized workflow's operational sequence.
- [x] Record formal Research Owner approval of the complete consolidated Group 1 documentation contract, including Decisions 1–26 and the corrected evidence cross-reference (Owner Decision 27, 2026-12-20). This grants no operational authorization.

Formal approval covers the consolidated Group 1 documentation contract only. No annotation, collection, ingestion, experiment, freeze, adjudication, package acceptance, operational sign-off, Phase 9.8 closure, or Phase 10 work is authorized by this document.
