# Phase 9.8 Reviewer Governance Proposal

**Project:** NeuroGraph-RAG  
**Decision status:** Governance structure approved in principle on 2026-12-02; no people or operational controls assigned or implemented  
**Prepared:** 2026-12-02  
**Scope:** Prospective Phase 9.8 annotation governance for the 20-question MuSiQue smoke cohort

This proposal describes a recommended governance arrangement from the existing project records. It does not appoint people, authenticate identities, change reviewer registries, freeze v2, or authorize annotation before formal v2 release.

## Existing facts and proposed roles

The project records contain two separate annotator workspaces registered as `reviewer-a` and `reviewer-b`, each with `guidelines-v1` metadata and role `annotator`. The existing `adjudicated` workspace also registers `adjudicator-1` as an `adjudicator`, alongside the two annotator pseudonyms. These are local pseudonym records; the CLI does not verify the real-world identity or qualifications of the person using a pseudonym. These existing registrations and their historical metadata must remain unchanged.

**Recommendation:** Use two independent reviewers and one separate adjudicator for prospective v2 work. The labels `reviewer-a`, `reviewer-b`, and `adjudicator-1` may be reused as role pseudonyms in new, separately created v2 workspaces only if the owner confirms the human assignments. Reusing a pseudonym must not relabel existing `guidelines-v1` work as v2. The real names, credentials, organizational affiliations, conflicts of interest, and confirmation that the three roles belong to separate people are not established in the inspected records and remain unassigned.

The adjudicator should not act as either independent reviewer or see either reviewer's work until both independent submissions have been frozen. The adjudicator resolves disagreements and records rationale; they are not a third independent vote.

## Independent workspaces, blindness, and coordinator binding

Before work begins, create two new, equivalent v2 working copies from the same input manifest and released guideline. Give each reviewer only their own workspace. Do not expose one reviewer's draft to the other or to the adjudicator before both independent submissions have been frozen. Keep answers, decomposition answers, support flags, and other evaluation labels outside reviewer materials.

For blind paragraph graph annotation, the proposed collection sequence is:

1. Give each reviewer an independent copy of the blind paragraph context and guideline. The copies must contain the same prepared paragraph IDs, original text, and provenance needed for evidence work, without question answers or support labels.
2. Have each reviewer independently submit their paragraph-level draft, preserving the author's pseudonym, annotation UUIDs, source hashes, exact spans, and entity/relation references.
3. Freeze each reviewer submission separately before either is shared. Preserve the snapshots and their inventories as immutable records.
4. After both are frozen, a coordinator binds each paragraph draft to the valid question–paragraph occurrences using a separate crosswalk. The binding must preserve authorship, source provenance, and dependent relation/entity/span UUID references; it must not alter the reviewers' judgments or expose evaluation labels.
5. Reconcile the paragraph-ID and occurrence coverage separately, then merge frozen submissions into a new adjudication workspace. Adjudication follows comparison of the two independent records.

The current local CLI does **not** support paragraph-only annotation saving: annotation records require a `question_id` and validation requires a valid question–paragraph pairing. The blind independent draft and subsequent binding sequence therefore needs a controlled coordinator process outside the current save command, or a separately approved and implemented tool change. Do not describe the current CLI as enforcing blind paragraph-only collection.

## Access controls and current tooling limits

Separate directories and `reviewer_id` strings organize work, but they are not authentication or security controls. The CLI has no login, credential check, role-bound access enforcement, or mechanism preventing a user with filesystem access from reading another workspace. Its workspace lock coordinates concurrent writes; it does not control who can open files. CLI registration records a pseudonym, guideline version, and role, and the validator checks record metadata and reviewer independence; neither verifies the human behind the pseudonym.

**Recommendation:** Store each live working copy in a location accessible only to its assigned reviewer and a designated custodian, using separate operating-system accounts and enforced directory permissions or an approved access-controlled document platform. Keep the pseudonym-to-real-person assignment list in a separate, access-restricted location. Do not put credentials or the identity key in annotation ledgers. Restrict the adjudication workspace to the adjudicator and coordinator until independent snapshots are frozen. Preserve an access log if the chosen platform supports it.

The project owner must select and approve the actual storage platform, account/permission model, auditability requirements, pseudonym identity custodian, and access exception process. These controls are not provided by the current local CLI and have not been independently provisioned by this proposal.

## Submission, revision, and adjudication preservation

For each reviewer, preserve the complete working submission and a separately frozen snapshot plus SHA-256 inventory before comparison. The CLI has no freeze or export command; copying to a new directory and creating an inventory is a separate operational step. Do not edit a frozen snapshot or its inventory. Merge frozen copies only into a new destination; merge does not freeze or hash its inputs.

Keep every substantive revision as a new annotation record with a new UUID and a link or documented mapping to the superseded record. Retain rejected, superseded, and uncertain records and their rationales rather than deleting them. Preserve review decisions, disagreement records, retained/excluded IDs, adjudicator rationale, final statuses, and the final approved record set. Freeze the adjudication result and inventory separately after completion.

The current CLI updates an existing draft's status/review fields in its JSONL ledger when a review action is recorded. It does not provide a complete append-only event log for every intermediate edit or all prior review actions. Therefore, capture controlled versioned backups or snapshots at agreed milestones, and do not rely on the live ledger alone as a complete revision history. Any stronger immutable event-history requirement would need a separately approved process or implementation change.

## Coordinator and coverage reconciliation

**Recommendation:** Appoint one neutral coordinator who is not Reviewer A, Reviewer B, or the adjudicator. The coordinator should control the blinded input copies, maintain the restricted pseudonym-to-person mapping if approved, perform post-freeze question binding, preserve the frozen handoffs, and produce the coverage reconciliation. No coordinator is named or appointed in the inspected records.

The reconciliation must verify two different units for each reviewer: all **391 prepared paragraph IDs** and all **400 distinct `(question_id, paragraph_id)` occurrences**. It should identify the expected unit from the prepared manifests, the corresponding reviewer decision/record IDs and statuses, duplicate or missing coverage, and any excluded unit with a documented reason. Repeated references to a paragraph count once toward the 391-ID total and separately for each distinct question pair toward the 400-pair total. The coordinator should provide a summary proving both denominators independently and retain the underlying crosswalk for audit. The artifact format, storage location, coordinator, and sign-off responsibility require owner approval; no such appointment or approved artifact is asserted here.

## Retention and access decisions still open

The owner must decide:

- Which approved storage platform and access model will host drafts, frozen reviewer snapshots, adjudication records, and reconciliation artifacts.
- Who can access each item, including the coordinator, identity custodian, adjudicator, and any technical administrator; whether and how access is logged.
- How the pseudonym-to-real-person mapping is protected and who may inspect it.
- Retention periods for working drafts, superseded versions, frozen snapshots, inventories, adjudication records, crosswalks, access logs, and identity mappings; the applicable deletion or legal-hold process.
- Whether frozen records are retained indefinitely as research provenance or for a fixed owner-approved period. No retention period is specified by the inspected records.
- Who signs off that the 391-ID and 400-pair reconciliation is complete and where the approved artifact is preserved.
- The named reviewers, named adjudicator, named coordinator, and confirmation that these are separate human assignments with appropriate qualifications and no disqualifying conflicts.

## Owner decision recorded — approved in principle, 2026-12-02

The owner approved the proposed structure in principle: two independent human reviewers identified by the pseudonyms `reviewer-a` and `reviewer-b`; one separate human adjudicator identified by `adjudicator-1`; and one neutral coordinator who is neither a reviewer nor the adjudicator. Reviewer submissions remain separate until both are frozen, and the adjudicator may access them only afterward. Preserve original submissions, revisions, snapshots, inventories, crosswalks, and adjudication history. The coordinator is responsible for reconciling the 391 paragraph IDs and 400 question–paragraph pairs, subject to an approved sign-off procedure. Keep identity mapping separate from annotation records with restricted access.

This is approval of the governance structure only. It does not appoint individuals, select a storage platform or actual access-control method, establish retention periods, approve reconciliation sign-off, formally approve or freeze v2, or authorize a freeze.

## Remaining owner decisions and status

- Human identities, role acceptance, and appointment of the two reviewers and separate adjudicator remain pending; pseudonyms do not identify or authenticate people.
- Coordinator appointment remains pending.
- Storage platform and implemented, enforceable access controls remain pending; the proposal has not provisioned or enabled any controls.
- Identity-mapping custodian and the mapping's access rules remain pending.
- Retention and deletion rules for drafts, snapshots, inventories, crosswalks, adjudication history, logs, and identity mappings remain pending.
- Reconciliation sign-off procedure, signatories, and final Phase 9.8 closure authority remain pending.
- The reconciliation artifact format and location remain pending.
- The CLI remains a local workflow aid: it does not authenticate users, enforce filesystem permissions, or support paragraph-only saves.

**Status:** Structure approved in principle. Phase 9.8 remains open; v2 remains DRAFT; Phase 10 remains blocked.
