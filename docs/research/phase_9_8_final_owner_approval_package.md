# Phase 9.8 Final Owner Approval Package

**Project:** NeuroGraph-RAG  
**Prepared:** 2026-12-03  
**Purpose:** Consolidate owner decisions and outstanding approval gates before prospective v2 release  
**Current state:** Phase 9.8 OPEN; guideline v2 DRAFT, not formally approved or frozen; Phase 10 BLOCKED

This package organizes prior decisions and remaining owner choices. It does not appoint people, provision security, change historical records, formally approve or freeze v2, authorize an experiment, or unblock Phase 10.

## Status meanings

- **Approved:** Explicit owner decision for prospective use; limited to the stated scope.
- **Approved in principle:** Policy direction approved, but operational details, formal guideline approval, implementation, or sign-off remain open.
- **Proposed:** A design recommendation only; not an owner decision or implemented control.
- **Pending:** An owner decision or technical/operational prerequisite remains incomplete.
- **Verified:** Evidence exists that a bounded check was performed. Verification does not imply broader approval or readiness.

## 1. Owner decisions already recorded

| Decision | State and date | Scope and limit |
|---|---|---|
| Prospective agreement methodology and integrity gates | **Approved — 2026-12-02** | Six matching rules; descriptive-only reporting for the 20-question smoke pilot; no numerical semantic pass/fail thresholds or confidence intervals; 100% coverage for 391 paragraph IDs, 400 question–paragraph pairs, and 20 plans per reviewer; 100% exact source validation for accepted evidence; adjudication reported separately. Historical reviewer work remains exploratory, not preregistered. |
| Complete 15-predicate smoke-pilot roster | **Approved — 2026-12-02** | Core: `born_in`, `located_in`, `part_of`, `member_of`, `founded_by`, `authored_by`, `created_by`, `employed_by`, `educated_at`. Conditional: `born_on`, `founded_in`. Optional and evidence-triggered: `operated_by`, `received_award`, `competes_in`, `home_venue`. Deferred: `cousin_of`, `launched_by`, `holds_role_at`, `named_after`, `influenced_by`. Rejected: `related_to`, `date_of`. This does not enforce predicates in code or approve all of v2. |
| Predicate boundaries and temporal modeling | **Approved in principle — 2026-12-02** | Preserve `part_of`/`member_of`, `authored_by`/`created_by`, `founded_by`/`founded_in`, `operated_by`/`employed_by`, `home_venue` versus ownership/membership, and `competes_in` versus membership. Authorship and creation may coexist only with independent explicit evidence. Venue and competition cannot be silently mapped to membership or part-of. Use qualifiers for dates by default; date entities only when independently meaningful for graph queries. Use temporal qualifiers for time-bounded membership. |
| Qualifier conventions | **Approved in principle — 2026-12-02** | Proposed keys are `time`, `time_start`, `time_end`, `role`, `degree`, `scope`, and `polarity` (`positive` or `negative`). Preserve source precision; interval bounds are inclusive; open intervals include only evidenced bounds; non-contiguous membership periods are separate claims. Matching is exact; historical `year` is not silently converted to `time`. Implementation/schema compatibility remains unresolved. |
| Prospective protocol supersession | **Approved — 2026-12-02** | V2 supersedes `musique_annotation_protocol.md` only after formal v2 approval and an effective date. The older protocol remains unchanged; no retrospective reclassification is permitted. |
| Reviewer-governance structure | **Approved in principle — 2026-12-02** | Two independent reviewers use pseudonyms `reviewer-a` and `reviewer-b`; a separate adjudicator uses `adjudicator-1`; a neutral coordinator is distinct from those roles. Reviewers cannot access each other's submissions before both are frozen; adjudicator access follows both freezes. Preserve originals, revisions, snapshots, inventories, crosswalks, and adjudication history. Coordinator is responsible for 391/400 reconciliation subject to approved sign-off. Identity mapping is separate and restricted. No person is appointed by this decision. |
| Institution-managed storage availability | **Owner-confirmed unavailable or unconfirmed — 2026-12-02** | Windows accounts and NTFS were assessed as a fallback, not yet approved or implemented. No platform, account, permission, or backup target is assumed configured. |
| Phase boundaries | **Approved direction — 2026-12-02** | Phase 9.8 remains open. Phase 10 stays blocked until required Phase 9 and independent E6/E7 gates pass. The prior decisions do not authorize Phase 10, 500-question ingestion, paid provider calls, or changes to Phase 8 answer-release gates. |

Authoritative decision text is in [`phase_9_8_owner_decision_record.md`](phase_9_8_owner_decision_record.md); predicate and qualifier guidance is in [`musique-annotation-guidelines-v2.md`](musique-annotation-guidelines-v2.md).

## 2. Current project facts versus proposed controls

### Verified or documented facts

- Existing reviewer and adjudication registries use `reviewer-a`, `reviewer-b`, and `adjudicator-1` with `guidelines-v1` metadata. These are pseudonyms, not verified real-world identities. Preserve those records as historical.
- Windows readiness inspection found Windows 11 Home Single Language, local NTFS D:, no domain join, and no local Windows accounts named for the proposed pseudonyms or coordinator/custodian roles.
- The D: root grants `Authenticated Users` Modify and `BUILTIN\Users` Read & Execute, inherited through project and annotation directories. Existing reviewer and frozen folders are not isolated. No role-specific ACLs were observed.
- Audit policy and directory SACLs could not be read due insufficient privilege. Backup tools are present, but backup status/shadow copies could not be confirmed. These controls are **unverified**, not proven absent.
- Phase 9.5 passed isolated infrastructure testing using the 20-question cohort (391 unique paragraphs, 400 occurrences, 436 chunks). The import stayed unpublished and was withdrawn in the disposable environment. This is not a published canonical benchmark snapshot and does not authorize live ingestion.
- No benchmark experiment or genuine matched E6/E7 final-answer run has been executed. Phase 9 results are readiness/implementation evidence, not empirical results.

### Proposed, not implemented

- Dedicated future-v2 directory and protected per-role ACLs.
- Five distinct individual Windows accounts (reviewer A, reviewer B, adjudicator, coordinator, identity custodian) and associated role groups.
- Staged adjudicator permission transition after two independently verified freezes.
- Auditing, protected off-device backup, restoration testing, identity-map custody, retention, and sign-off controls.
- Coordinator-created blind-draft crosswalk and separate 391-ID/400-pair reconciliation artifact.

Details and role-level access matrices are in [`phase_9_8_windows_access_readiness.md`](phase_9_8_windows_access_readiness.md), [`phase_9_8_storage_access_options.md`](phase_9_8_storage_access_options.md), [`phase_9_8_v2_workspace_security_design.md`](phase_9_8_v2_workspace_security_design.md), and [`phase_9_8_windows_security_implementation_checklist.md`](phase_9_8_windows_security_implementation_checklist.md). These are plans, not evidence that controls exist.

## 3. Role assignments, acceptance, and responsibilities

| Role | Approved structure | Still required before work |
|---|---|---|
| Reviewer A (`reviewer-a`) | Independent human reviewer | Name/identity reference, acceptance, qualifications/conflicts review, individual Windows account mapping; no appointment recorded. |
| Reviewer B (`reviewer-b`) | Independent human reviewer, separate from A | Name/identity reference, acceptance, qualifications/conflicts review, individual Windows account mapping; no appointment recorded. |
| Adjudicator (`adjudicator-1`) | Separate human; not a third agreement vote | Name/identity reference, acceptance, qualifications/conflicts review, individual account; no appointment recorded. Must not see either submission until both are frozen. |
| Coordinator | Neutral role distinct from both reviewers and adjudicator | Appoint a person and account; confirm role acceptance and permissible pre-freeze access; own blind staging, post-freeze binding, preservation handoffs, and reconciliation. No appointment recorded. |
| Identity custodian | Restricted handling of pseudonym-to-person mapping | Appoint custodian, decide whether distinct from coordinator, set access list and location. No appointment recorded. |
| Security administrator / freeze operator / verifier / backup operator | Trusted technical responsibilities | Name authorized individuals, separation of duties, emergency access, and audit requirements. No appointments recorded. |

The local CLI only records pseudonym, guideline version, and role; it does not authenticate a person or enforce directory permissions. Do not infer role acceptance from existing registry entries.

## 4. Coordinator and 391/400 reconciliation requirements

For **each reviewer**, verify two independent coverage units:

1. **391/391 prepared paragraph IDs:** each unique immutable ID in `paragraph_tasks.json` has its required final paragraph-review coverage. Repeated occurrences of one ID do not increase this denominator.
2. **400/400 distinct question–paragraph pairs:** each unique `(question_id, paragraph_id)` in the occurrence manifest is accounted for. The same paragraph under two questions is one paragraph ID but two occurrence pairs. Duplicate ledger rows do not increase pair coverage.
3. **20/20 plans:** one independent plan per question per reviewer.
4. **Evidence integrity:** 100% of accepted spans resolve to the exact canonical source and pass original-text/hash/offset/slice checks.

The coordinator's artifact should contain the expected unit inventories; reviewer-specific decision/record IDs and status; source paragraph ID; bound question-pair mapping; duplicate, missing, unmatched, or excluded units; exclusion reasons; summary denominators; reconciliation author/time; and sign-off. The artifact format, location, coordinator, verifier, and final acceptance authority are not yet approved. The CLI's progress validator does not independently establish the 400-pair count, and paragraph-only graph draft collection/binding is outside the current question-bound save workflow.

## 5. Windows security implementation authorization

Windows/NTFS is the proposed fallback because institution-managed restricted storage is not confirmed. It is **not ready now**: inherited `Authenticated Users: Modify` prevents reviewer separation; existing frozen paths are writable; role accounts are absent; audit and backup states are unknown.

Before an authorized administrator changes anything, the owner must approve:

- Windows Home as host, dedicated v2 root path, administrator, and account-management method.
- Five separate standard individual accounts and whether coordinator and identity custodian are separate people.
- Exact role ACL matrix, including coordinator access before freeze and permissions enabling adjudicator access only after both submissions are frozen.
- Removal of broad inherited access **only within the new v2 root**; required SYSTEM/admin exceptions; role-group membership and audit of administrator access.
- Identity-map location/custodian; audit events/log custody/retention; separate backup target/access/retention; recovery-test responsibility.
- Test evidence required before live annotation is permitted.

Implementation, when separately authorized, must use a new dedicated root and harmless test directories first. It must not change the existing project root, historical reviewer directories, `adjudicated`, `frozen`, submissions, schemas, validators, or code. Verify positive and negative effective access as each role; test the pre-freeze adjudicator denial and post-freeze grant; inspect audit events; test backup restore; and obtain security sign-off.

## 6. Preservation, freeze, and sign-off

### Historical preservation

Do not rewrite historical reviewer identities, `guidelines-v1` metadata, submissions, revisions, adjudication, frozen snapshots, or SHA-256 inventories to imply v2 use. Any retrospective comparison is exploratory, not preregistered agreement. The older protocol remains unchanged as a historical record.

### Prospective freeze sequence

1. Formally approve the complete v2 text, set the effective date, and approve its freeze/inventory procedure.
2. Release identical approved input manifests and guideline materials in separate, protected reviewer workspaces.
3. Each reviewer attests their submission is closed. A freeze operator copies each complete submission to its own archive and creates the approved inventory. A second verifier checks each snapshot and inventory. Preserve the live original and revisions.
4. Only after both freeze attestations are verified, the coordinator records the gate and the authorized administrator grants the adjudicator access to both frozen submissions and the adjudication workspace. Do not grant access to live reviewer folders.
5. Preserve the coordinator crosswalk and coverage report; then adjudicate and retain all disagreements, rationales, retained/rejected IDs, reviews, revisions, and final records.
6. Freeze the final adjudication result and its inventory separately. Sign-off follows an owner-approved responsibility matrix: reviewer attestations, freeze operator, independent verifier, coordinator reconciliation, adjudicator record, and owner/Phase 9.8 closure authority.

NTFS read-only ACLs do not prevent a privileged administrator from changing permissions. If stronger immutability is required, approve a retention-locked or write-once archive. The local CLI does not freeze, export, hash, or provide a complete append-only revision log.

## 7. Retention, backup, audit, and access policy decisions

No periods, platforms, or control configurations are currently approved/verified. Owner decisions must set:

- Retention/deletion and legal-hold rules for drafts, superseded revisions, frozen submissions, inventories, crosswalks, adjudication history, final records, audit logs, backups, and identity mapping.
- Whether frozen research records are retained indefinitely or for a specified owner-approved term.
- Access to live workspaces, frozen snapshots, adjudication files, crosswalk, identity mapping, audit logs, backups, and administrator/backup-operator access.
- Required successful/failed audit events (read, write, delete, rename, ACL/owner change, access transition), log custodian, review cadence, log protection, and retention.
- Separate backup device/service, encryption/access boundary, versioning, restore test, and responsible operator. Same-disk copies are not sufficient as the sole backup.

The CLI is a local workflow tool, not an authentication or access-control mechanism. A single shared Windows login cannot isolate reviewers. Privileged administrator and backup access remain residual trusted access and must be narrowly assigned and audited.

## 8. Protocol conflict resolution and supersession

**Approved — 2026-12-02:** `musique-annotation-guidelines-v2.md` will prospectively supersede `musique_annotation_protocol.md` only once v2 receives formal approval and an effective date. Keep the old protocol unchanged and do not retrospectively reclassify submissions.

For future v2 work, the approved resolution of known conflicts is:

- **`plan_source`:** not supported by the local Plan schema; v2 does not require it. Any future addition needs separate schema/workflow approval.
- **Decomposition subquestions:** current reviewer question view does not expose them. Do not claim decomposition-assisted review unless a later approved interface provides it, and do not infer what past reviewers saw.
- **Evaluation labels:** answers, support flags, and other gold labels stay outside reviewer annotations, retrieval/graph payloads, and prompts; retain them only in a segregated evaluation artifact.
- **Quote hashes:** local evidence uses `start`, `end`, `quote`, paragraph provenance hashes, and exact Unicode slicing. No unsupported excerpt-hash field is required.
- **Quality thresholds:** 100% required coverage and exact source validation are integrity gates. Report agreement descriptively for this 20-question smoke pilot; no numerical semantic pass/fail thresholds or confidence intervals.

These resolutions govern future documentation only after formal v2 release; they do not change schemas, code, validators, or earlier work.

## 9. Formal v2 approval and Phase 9 exit gates

Formal v2 approval is **pending**. Before prospective annotation begins:

1. Resolve the outstanding owner decisions below and any guideline contradictions; approve full text and effective date.
2. Freeze the approved guideline and preregistration under the approved release process. The preregistration must operationalize entity crosswalks, predicate/evidence alignment rules, stable claim keys, and the reporting template without changing the owner-approved matching rules.
3. Implement and verify access controls, blind-copy handling, revision preservation, freeze and sign-off procedure, audit, and backup/recovery.
4. Complete independent reviewer annotation, adjudication, 391/400/20 coverage per reviewer, and 100% exact source validation. Report exploratory historical analyses separately.
5. Complete coordinator reconciliation and owner-approved sign-off. Run local structural/provenance/workflow validation and separate Phase 7 structural validation (`AGRAQueryPlan.model_validate` and `AGRAExecutionRequest.model_validate`); do not treat local validation as agreement or semantic correctness.
6. Complete canonical source mapping and Phase 6 span verification readiness; validate the Phase 7-to-Phase 8 integration and applicable E6 compatibility design on a synthetic or separately approved fixture.
7. Recheck dataset license and split access, freeze experiment configuration/provider settings, and preregister endpoints, missing-run policy, multiplicity, power/threshold choices where applicable before inspecting held-out results.

**Current Phase 9 evidence:** Phase 9.5 isolated integration passed for disposable 20-question staging and withdrawal, with no published MuSiQue snapshot. Phase 9.6 pilot preparation produced the 20-question, 391-paragraph, 400-occurrence workspace, but the required prospective v2 annotation, adjudication, and approval gates remain open. The Phase 9 results register reports no benchmark experiment or empirical result. Phase 9 exit is therefore **NO-GO**.

## 10. Separate E6/E7 prerequisites for Phase 10

Phase 10 remains **BLOCKED** even after Phase 9.8 closes unless the separate E6/E7 and experiment prerequisites pass:

1. Import and publish/freeze one canonical MuSiQue-Ans development snapshot with exact paragraph-to-document/chunk mapping, reviewed source-group policy `musique-unknown-origin-v1`, explicit Qdrant indexing, and reconciled graph projection. Phase 9.5's disposable snapshot was unpublished and withdrawn; it is not this artifact.
2. Produce complete externally validated Phase 7 plans for every question and bind them to that snapshot. Dataset decomposition is not automatically an accepted plan.
3. Create graph assertions and evidence annotations independently of hidden answers/support labels. Resolve all evidence to canonical source. E7 requires relevant spans to pass Phase 6 verification.
4. Use one stored source run/candidate pool for both arms. Require `candidate_stream_matched=true` and identical snapshot, query-plan ID/version, hard budgets, graph assertion IDs, and candidate evidence references. Record explicit `snapshot_match`, `budget_match`, and `query_plan_match` booleans. Preserve every attempted, eligible, excluded, and failed pair with reason.
5. Validate a genuine Phase 7-to-Phase 8 stored-handoff path; no current orchestrator derives the pair-match fields or drives this pipeline end to end.
6. Resolve the E6/Mode A incompatibility without weakening Phase 8 gates. The Phase 8 validator requires enabled source verification and verified Phase 6 results, so Mode A cannot currently pass the normal answer-release path. Before implementation, choose either a Phase 7-only ablation with no `ANSWER_RELEASED` result or a separately approved, default-disabled E6 experiment adapter that preserves Mode A status, applies the same Phase 8 generation/citation/claim checks as E7, and fails closed on identity mismatch.
7. Freeze Groq provider/model, prompt, generator/verifier versions, temperature, token cap, timeout/retries, seed, budgets, and effective request settings. Use identical Phase 8 settings in both arms. The selected provider has not been called. Store raw per-example claims, citations, verification outcomes, provider metadata, latency/usage, final release result, and exclusion rationale.
8. Approve/freeze the E6/E7 estimand, adapter boundary, dataset/split, configuration, metrics, and analysis before the 20-question pilot. Phase 7 replay by itself is not a matched final-answer experiment.

Only after Phase 9 completion, E6/E7 prerequisites, experiment-specific approvals, and independent owner authorization may Phase 10 be considered. Nothing in this package authorizes it.

## 11. Dependency-ordered completion roadmap

1. **Owner governance decisions:** Make the choices in Section 12, especially identities/acceptance, coordinator/custodian, host/admin, exact access matrix, retention, audit/backup, and sign-off authority.
2. **Security implementation readiness:** Authorized administrator prepares only the new v2 root, provisions separately approved standard accounts, applies protected ACLs, tests denial/allow paths, audit logging, backup/restore, and documents evidence. Do not alter historical directories.
3. **Release preparation:** Resolve guideline wording and technical preregistration artifacts; owner formally approves v2 and effective date; freeze the guideline and approved annotation inputs under a controlled inventory process.
4. **Prospective annotation:** Collect independent submissions under isolation; freeze both before sharing; bind blind paragraph drafts; reconcile 391 IDs, 400 pairs, and 20 plans; validate exact spans; adjudicate; freeze final records; obtain all sign-offs.
5. **Phase 9/E6-E7 readiness:** Establish canonical snapshot, validated plans, independently annotated graph/evidence, Phase 6 verification, matched replay path, E6 compatibility decision, identical frozen generation settings, integration evidence, and preregistered analysis.
6. **Phase 9 completion review:** Owner reviews coverage, provenance, adjudication, experiment artifacts and exclusions; closes Phase 9 only when its approved criteria pass.
7. **Phase 10 authorization:** Separate owner decision after all Phase 9 and E6/E7 gates pass. Phase 10 remains blocked until then.

## 12. Exact owner decisions required next

1. **People:** Name the two reviewers, adjudicator, coordinator, identity custodian, security administrator, freeze operator, independent verifier, audit-log custodian, and backup operator; confirm role acceptance, distinctness, qualifications, conflicts, and whether coordinator and identity custodian are separate.
2. **Host and access:** Approve Windows Home/NTFS as the fallback, dedicated root path, responsible administrator, individual-account naming, exact ACL matrix, coordinator pre-freeze visibility, emergency admin access, and the post-freeze adjudicator grant/revocation procedure.
3. **Identity policy:** Name the identity custodian; approve the separate mapping location, permitted readers, access logging, and handling if a person changes role.
4. **Retention and resilience:** Set retention/deletion/legal-hold rules by record type; select separate backup target; approve backup/restore permissions, encryption/access boundary, log retention, audit events, and restoration-test owner.
5. **Reconciliation and closure:** Approve the 391/400 crosswalk format/location, exclusions policy, independent verifier, coordinator sign-off, adjudication/final-record sign-offs, and final Phase 9.8 closure authority.
6. **Formal release:** After prerequisites and text review, formally approve full v2, set effective date, and separately authorize guideline freeze/inventory. This package does not provide that approval.
7. **Phase 10:** No decision now; revisit only after the Phase 9 and E6/E7 gates are documented as passed.

**Current decision:** This package is a consolidation for owner review. It does not close Phase 9.8, approve or freeze v2, modify historical records, implement security, or unblock Phase 10.
