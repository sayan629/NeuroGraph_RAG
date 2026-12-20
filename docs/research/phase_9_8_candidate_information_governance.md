# Phase 9.8 Candidate Information Governance

**Project:** NeuroGraph-RAG  
**Prepared:** 2026-12-03  
**Status:** Governance proposal with B1–B6 decisions recorded; B6 authorizes planning only; candidate-information collection is not authorized  
**Scope:** Prospective recruitment for the 20-question MuSiQue smoke cohort

This document proposes how candidate responses, contact details, and identity-to-role mappings could be handled. It does not appoint anyone, authorize collection, assert any configured security control, formally approve or freeze guideline v2, authorize annotation, or unblock Phase 10.

## 1. Status and governing principles

The owner approved the following recruitment principles on 2026-12-02: voluntary participation; clear project and workload disclosure; minimum necessary candidate information; separation of identity information from reviewer pseudonyms; restricted access; no publication of candidate details without permission; and explicit acceptance before appointment.

That approval does not authorize collecting candidate information. Collection may begin only after the owner separately approves the access method, storage location, custodian, remaining retention/deletion procedures, and appropriate safeguards are verified. No calendar retention duration or post-verification schedule is established here; no candidate identity, role appointment, storage platform, or control configuration is established.

On 2026-12-02, the owner also explicitly decided that the recruitment contact and identity custodian must be separate people. This separation rule is **OWNER-APPROVED**; both roles remain **NOT APPOINTED**.

### Owner decisions B1–B5 — recorded 2026-12-04

The owner decisions below were recorded on 2026-12-04; a separate decision date was not supplied. These are policy decisions or deferrals, not operational authorization:

- **B1 — Storage selection DEFERRED:** wait until institutional storage availability and local safeguards can be evaluated. No location is selected or configured; no collection or outreach is authorized.
- **B2 — Minimum-access model POLICY APPROVED:** recruitment contact and identity custodian are separate; selection decision-makers receive coded references and minimized summaries; coordinator, reviewers, and adjudicator receive no candidate identities by default; administrator and backup access must be restricted and audited; emergency access requires explicit owner approval. No appointments, access provisioning, or collection are authorized.
- **B3 — Minimum-retention principle, three class-specific policies, and Decisions 4–5 APPROVED — 2026-12-04; Decision 6 separately approved (approval date not recorded here):** (1) identifiable candidate information is retained only while genuinely needed for the approved selection and appointment process, then securely deleted when that purpose ends, subject to institutional requirements and legal holds; (2) genuinely non-identifying coded assessment records are retained only through the research project and its formal verification period, with appropriate access restrictions, then securely disposed of once both are complete according to applicable institutional retention requirements and legal holds and any applicable approved retention schedule, with no indefinite-retention default; (3) identity mappings are kept separately from coded assessment records, restricted to the designated identity custodian, and retained only while genuinely necessary for the approved selection and appointment process, then securely deleted subject to institutional requirements and legal holds; (4) the selection and appointment purpose is formally ended only when the process has been formally closed, any approved review or appeal period has concluded, and applicable institutional retention requirements and legal holds have been considered and take precedence. This definition informs the retention/deletion trigger for identifiable candidate information and identity-mapping records; Decision 6: before treating a relevant selection/appointment, research, or formal-verification period as complete for retention/deletion purposes, require a documented closure attestation by the responsible authorized role, supported by dated evidence. The evidence and relevant records must be independently reviewable. Do not initiate deletion solely on informal judgment. No responsible role is appointed here. Exact schedule details, operational attestation/review procedures, evidence confirming the Decision 4–6 conditions, rules for other record classes, legal-hold application, and backup expiry remain pending. No collection, processing, or deletion is authorized.
- **B4 — Consent and withdrawal principles APPROVED:** voluntary participation, explicit opt-in, clear project/workload disclosure, private correction/withdrawal routes, and permission before publication of candidate details. The information sheet, detailed procedures, post-appointment handling, retention rules, and institutional requirements remain pending. No collection or outreach is authorized.
- **B5 — OWNER-ATTESTED — WRITTEN DETERMINATION HELD PRIVATELY:** the owner attests that institutional permission exists. Signed evidence is held privately and is not in the project repository; it has not been independently verified. No issuing authority, date, reference number, scope, or conditions are recorded or inferred here. This attestation does not authorize recruitment, outreach, personal-information collection, appointments, storage selection, access provisioning, or technical implementation.

These decisions do not select candidate-information storage or alter the separate deferral of independent archive-destination selection.

## 2. Verified facts and proposed controls

| Topic | Verified or recorded status | Recommendation in this document |
|---|---|---|
| Candidate status | No candidate has been identified, contacted, or appointed in the recruitment plan. | Do not imply outreach, consent, or appointment. |
| Windows environment | The readiness records describe Windows 11 Home Single Language on a local NTFS D: volume, with no domain join and no role-specific accounts identified. | Treat Windows/NTFS as a possible fallback only after owner approval and security testing. |
| Existing project-root access | The readiness records report inherited `Authenticated Users: Modify` and `BUILTIN\Users: Read & Execute` access under D:, including the project tree; reviewer isolation is not enforced there. | Do not store candidate information in the existing project tree or current shared root as configured. |
| Identity and roles | Existing pseudonyms are not authenticated identities; the identity custodian and recruitment roles are unappointed. The owner-approved rule requires the recruitment contact and identity custodian to be different people. | Use separate candidate references and a restricted identity mapping, managed only by explicitly authorized people. |
| Audit and backup | Audit policy/SACL visibility and backup status were unverified in the inspection records. | Verify effective logging, protected backups, and restore before collecting anything. |
| Institutional storage | Institution-managed restricted storage was recorded as unavailable or unconfirmed. | Reassess only if an approved restricted service becomes available; do not assume one exists. |

Source records: `phase_9_8_windows_access_readiness.md`, `phase_9_8_v2_workspace_security_design.md`, `phase_9_8_reviewer_governance_proposal.md`, `phase_9_8_owner_decision_record.md`, and `phase_9_8_final_owner_approval_package.md`.

## 3. Who may collect and access candidate information

### Proposed collection authority

**Proposed only—not an authorization:** one owner-designated recruitment contact may collect candidate responses only after applicable process approval, verification of safeguards, and a separate explicit owner authorization for candidate-information collection. None of these conditions currently authorizes collection; collection remains **NOT AUTHORIZED**. Any such person must be explicitly appointed and trained on minimization, confidentiality, access, withdrawal, and incident handling. The role could be assigned to the coordinator only if the owner explicitly appoints that person to recruitment and approves the added access; the recruitment contact must remain a different person from the identity custodian. The current coordinator role is not appointed and does not automatically confer access to candidate identities.

Until a named collector and restricted intake method are approved and verified, nobody should solicit or receive candidate personal information for this project. This document's invitation template in the recruitment plan must not be circulated in a way that collects replies until that condition is met.

### Proposed identity/contact access

Recommend least-privilege access:

- **Identity custodian:** access to the restricted identity/contact register and the mapping between candidate reference, verified person, and (only after appointment) reviewer/adjudicator pseudonym. The custodian is not appointed.
- **Recruitment contact:** access to the minimum identity/contact information needed to send the approved invitation, receive responses, communicate decisions, and process withdrawal. Appointment and access are pending owner approval.
- **Selection decision-maker:** receive candidate references and minimized qualifications, availability, prior-exposure, and conflict summaries. Direct identity access should be limited to cases the owner explicitly justifies and approves.
- **Reviewers, adjudicator, annotation coordinator, and annotation tooling:** no access to candidate names, contact details, CVs, or identity mapping by default. Annotation ledgers and reviewer registries must contain only approved pseudonyms and annotation-relevant metadata.
- **System/security administrator and backup operator:** privileged technical access is a residual risk. Limit, separate, and audit it under a policy approved before collection; do not treat technical capability as authorization for routine viewing.

The owner-approved separation between recruitment contact and identity custodian is mandatory. On 2026-12-04, the owner also approved in principle separating the identity custodian from the coordinator, system administrator, and backup/recovery operator, subject to feasibility assessment and independent verification. No person is appointed and this separation is not enforced. The owner must still approve the exact access list, emergency access, and any role overlap beyond these approved boundaries. No other role combination is assumed here.

## 4. Identity separation model

Recommend two separate stores under different access controls:

1. **Candidate information register:** a restricted record indexed by a randomly assigned candidate reference. Keep only the minimum required contact route, responses, disclosures, consent/withdrawal state, and recruitment decision needed for the approved process.
2. **Identity-to-role mapping:** a more restricted mapping from candidate reference to verified real-world identity and, only after the person explicitly accepts and the owner appoints them, the corresponding role pseudonym. Do not place real names or contact details in annotation workspaces, JSONL ledgers, reviewer registries, coverage tables, or frozen annotation submissions.

Candidate references should not encode names, email addresses, institutional affiliations, or role assignments. Do not create a mapping for a person who has not been appointed. Selection reviewers should use candidate references in evaluation notes wherever feasible. Keep the mapping separate from annotation records and grant access only to the owner-approved custodian and any explicitly approved substitute.

The proposed model requires owner approval of the candidate-reference format, record fields, mapping custodian, access list, and audit requirements. It is not implemented.

## 5. Restricted storage recommendation for the current environment

### Current readiness

The existing `D:\NeuroGraph-RAG` tree is not an acceptable candidate-information store in its observed state because broad inherited access prevents reviewer-level isolation. The local CLI does not authenticate users or enforce filesystem permissions. Windows audit configuration and backups were not verified. Windows 11 Home and NTFS are present, but the proposed role accounts, ACLs, audit rules, and protected backup are not configured.

### Recommended decision

**Pause candidate-information collection now.** Do not use the existing project directory, shared user profile, ordinary email inbox, or an unprotected removable drive as the authoritative candidate-information repository.

If no approved institution-managed restricted service is available, a **conditional local NTFS fallback** may be evaluated:

- Create a new, dedicated candidate-information location separate from the project tree, annotation workspaces, and frozen research archives. Use a path and volume selected by the owner after confirming the actual inheritance and baseline permissions.
- Use separate, named Windows accounts for the authorized custodian and any approved recruitment contact, with explicit least-privilege NTFS ACLs. Remove broad inherited access only within the new dedicated location after reviewing owner/admin recovery requirements. Do not alter current project or historical ACLs as part of this proposal.
- Restrict the identity mapping more tightly than the general candidate-response register. Keep annotation roles out of both stores.
- Verify device/volume protection and any encryption feature actually available and enabled on this Windows edition and hardware; do not assume BitLocker, Device Encryption, or any other protection is present.
- Configure and test access auditing, protected off-device backup, and restoration with harmless test records. Separate backup privileges from routine recruitment access where practicable.
- Record that Windows administrators can take ownership or change ACLs. NTFS permissions are not immutable against a privileged administrator; this residual trust must be accepted and audited, or a different approved platform chosen.

This is a recommendation, not an assertion that the location, accounts, permissions, encryption, audit, or backup exists. If the owner cannot approve and verify the required controls on Windows Home, continue the collection pause and select another restricted platform before outreach that requests personal information.

## 6. Identity custodian responsibilities

The identity custodian role is proposed and unappointed. If appointed, the owner should authorize the custodian to:

- Maintain the restricted candidate reference-to-identity/contact mapping separately from reviewer pseudonyms and annotation records.
- Grant or remove access only under the approved access list and document each access or mapping change.
- Verify identity-to-role mapping only after explicit role acceptance and an owner appointment; never infer appointment from an email, registry entry, or pseudonym.
- Process approved corrections, consent withdrawal, candidate withdrawal, retention review, and deletion requests according to the policy approved by the owner.
- Preserve a minimal audit trail of authorized collection, access, disclosure, correction, and deletion without unnecessarily duplicating personal information.
- Notify the designated owner/security contact of suspected unauthorized access and preserve incident evidence under the approved incident procedure.
- Confirm that backups and restored copies receive the same access restrictions and are deleted or retained under the approved policy.

The custodian must not make reviewer-selection or annotation judgments by virtue of custody alone and must not also serve as the recruitment contact. Separation from the coordinator, system administrator, and backup/recovery operator is approved in principle on 2026-12-04, subject to feasibility assessment and independent verification. Appointments, access provisioning, and enforcement remain pending.

## 7. Retention and deletion — three B3 class policies and Decisions 4–6 approved; operational details pending

Under B3, the owner approved the following policy directions for candidate-information record classes. Decisions 4–5 were approved on 2026-12-04; Decision 6 is separately approved, with no approval date recorded here. Decision 4 defines the formal end of the selection/appointment purpose for identifiable candidate information and identity-mapping records. Decision 5 requires secure disposal of coded assessment records once the research project and formal verification period are both complete, in accordance with applicable institutional retention requirements and legal holds, without an indefinite-retention default. Decision 6 requires a documented closure attestation by the responsible authorized role, supported by dated evidence, before treating relevant periods as complete; the evidence and records must be independently reviewable, and deletion must not be initiated solely on informal judgment. These decisions do not change the separate Group 2 deferrals for annotation/reconciliation-register records, frozen materials, audit history, or withdrawal-case operations. These are policy approvals only and authorize no collection, recruitment, outreach, processing, deletion, appointment, access provisioning, or technical implementation. The responsible authorized role is not appointed here. No exact calendar duration, institutional requirement, or legal-hold condition is supplied beyond the approved wording. Operational attestation/review procedures, secure-disposal procedure and verification, any applicable schedule details, other record classes, legal-hold handling, backup expiry, and deletion verification remain pending. No collection or deletion is authorized.

| Record class | Owner-approved B3 policy | Remaining implementation or decision details |
|---|---|---|
| Identifiable candidate information | Retain only while genuinely needed for the approved selection and appointment process; securely delete when that approved purpose ends, subject to institutional requirements and legal holds. Under Decision 4, the purpose formally ends only after formal process closure, conclusion of any approved review/appeal period, and consideration and precedence of applicable institutional retention requirements and legal holds. Under Decision 6, require a documented closure attestation by the responsible authorized role supported by dated, independently reviewable evidence; do not initiate deletion solely on informal judgment. | Responsible role/attestation procedure is not assigned; dated evidence and records must be made independently reviewable. Deletion evidence and handling across copies/backups remain unresolved. |
| Coded assessment records | Retain genuinely non-identifying coded assessment records only through the research project and its formal verification period, with appropriate access restrictions. Once both are complete, securely dispose of the records according to applicable institutional retention requirements and legal holds and any applicable approved retention schedule. Do not introduce an indefinite-retention default. Under Decision 6, require a documented closure attestation by the responsible authorized role supported by dated, independently reviewable evidence before treating either period as complete; do not initiate deletion solely on informal judgment. | Responsible role/attestation procedure is not assigned; dated evidence and records must be made independently reviewable. Verification that records are genuinely non-identifying, applicable institutional/legal-hold handling, any applicable schedule details, access restrictions, and secure-disposal evidence remain unresolved. |
| Identity-mapping records | Keep separate from coded assessment records; restrict access to the designated identity custodian; retain only while genuinely necessary for the approved selection and appointment process, then securely delete subject to institutional requirements and legal holds. Under Decision 4, the purpose formally ends only after formal process closure, conclusion of any approved review/appeal period, and consideration and precedence of applicable institutional retention requirements and legal holds. Under Decision 6, require a documented closure attestation by the responsible authorized role supported by dated, independently reviewable evidence; do not initiate deletion solely on informal judgment. | Responsible role/attestation procedure is not assigned; dated evidence and records must be made independently reviewable. Deletion evidence and handling across copies/backups remain unresolved. |
| Other record classes, including consent/withdrawal records, access/security audit logs, and backups | The minimum-only principle and prohibition on indefinite copies apply; no additional class-specific duration or deletion rule is approved here. | Owner approval is still required for the applicable class-specific purposes, schedule or trigger, access/custody, legal-hold treatment, backup expiry, and deletion evidence. |

No specific retention duration, institutional requirement, or legal conclusion is asserted here. Handling of working copies, exports, temporary files, mail attachments, and backups must follow later approved procedures; this document does not authorize deletion. Any later deletion record must follow approved rules and avoid retaining deleted personal details themselves.

## 8. Candidate consent and withdrawal

The owner approved the principles in B4: voluntary participation, explicit opt-in, clear project/workload disclosure, private correction and withdrawal routes, and no publication of candidate details without permission. This does not approve an information sheet or detailed operating procedure. Post-appointment handling and retention procedures for record classes not covered by the three approved B3 policies remain pending; no collection or outreach is authorized.

Recommend an approved candidate information sheet before requesting any substantive response. It should explain, in plain language:

- The project's purpose, the annotation roles, proposed tasks and workload, and that participation is voluntary.
- What information is requested, why it is needed, who can access it, how identity will be separated from pseudonyms, where it will be stored, and the owner-approved retention/deletion rules.
- That declining or withdrawing will not carry a penalty, and a private contact method and process for withdrawal or correction.
- Whether the candidate's information may be used in any report. The approved principle is not to publish candidate details without permission; no permission is assumed.
- Any approved compensation, schedule, confidentiality terms, and relevant institutional contact or ethics information, if applicable. Do not make claims until confirmed.

Proposed sequence: provide the information sheet; invite the candidate to opt in before collecting the minimum necessary information; record the choice under the approved restricted process; permit withdrawal at any time from recruitment; stop further contact on request; restrict/delete data according to the owner-approved rule; and document completion without copying unnecessary personal details into an audit note. The owner must determine how withdrawal is handled after appointment or after a role-related record has become part of the research provenance. Do not promise deletion beyond the approved policy.

This process is proposed and does not constitute an approved consent form or ethics determination.

## 9. Security verification required before collection

Before any candidate personal information is requested or accepted, require evidence that the owner-approved controls are effective:

1. **Roles and authority:** named collector, identity custodian, owner decision-maker, system administrator, and backup operator; explicit acceptance and separation-of-duties decision.
2. **Storage:** approved location outside the current broadly accessible project tree; actual NTFS volume, owner, inheritance, and ACLs inspected. No unresolved broad principal has read/write access.
3. **Positive and negative access tests:** authorized collector can create/read approved records; identity custodian can access the mapping; reviewers, adjudicator, and other non-authorized users are denied access. Treat privileged administrator access as a documented, restricted, and audited exception because NTFS administrators can change ACLs; do not claim they are technically unable to override them. Test using harmless dummy records, never real candidate data.
4. **Identity separation:** candidate-reference records and identity mapping have distinct paths/permissions; no name/contact appears in annotation folders, logs, or sample exports.
5. **Privilege and recovery:** administrator and backup access are documented, limited, and auditable; emergency access and response are tested. A shared Windows login is not accepted as reviewer isolation.
6. **Audit:** perform benign allow/deny/read/write/ACL-change tests and verify the required events are logged, protected, reviewable, and retained under the approved policy. Current audit/SACL state is unverified.
7. **Device protection and backup:** verify applicable device/volume protection instead of assuming it; prove a separate protected backup is made and restored to a test location with the intended ACLs intact. Current backup state is unverified.
8. **Withdrawal/deletion rehearsal:** use dummy candidate records to exercise correction, withdrawal, deletion, backup expiry, and access revocation according to the approved procedure.
9. **Independent sign-off:** a verifier who did not configure the controls records test evidence and confirms each owner-approved criterion. The owner gives a separate written authorization to begin collection only after reviewing that evidence.

If a test fails or the required evidence is unavailable, do not collect candidate information. Remediate under separate authorization or use another owner-approved platform and repeat verification.

## 10. Practical recruitment workflow

1. **Owner decisions:** approve the exact collector and access list, identity custodian, restricted storage location/method, remaining retention/deletion procedures and schedules, withdrawal process, recruitment channels, information sheet, and applicable institutional review requirements.
2. **Provisioning authorization:** only after approval, authorize an administrator to configure the new candidate-information location and necessary accounts/ACLs. This document performs no provisioning.
3. **Independent security verification:** run the dummy-record tests in Section 9; retain evidence and obtain owner sign-off. No real candidate information is used in testing.
4. **Prepare approved outreach:** use the neutral invitation from `phase_9_8_reviewer_recruitment_plan.md`, updated with the owner-approved information sheet, confirmed workload/schedule, and contact route. Do not circulate it before the intake channel is approved and verified.
5. **Receive opt-in and minimum information:** the authorized collector receives only needed details through the approved channel and stores them in the candidate register. The identity custodian maintains the separate identity mapping. Do not collect annotations, answers, credentials, or unnecessary documents.
6. **Evaluate candidates:** use the recruitment plan's qualification and conflict checklist; provide decision-makers coded summaries where feasible. Record decisions without adding names to annotation data.
7. **Acceptance and appointment:** obtain explicit role acceptance; the owner separately appoints the selected person. The custodian maps the accepted candidate reference to the role pseudonym only after both steps. Declining or silence is not acceptance.
8. **Close recruitment records:** notify candidates under the approved process; handle withdrawals and corrections; apply the approved class-specific retention/deletion policies and any later-approved schedule to working and backup copies; preserve only authorized minimal audit evidence.
9. **Keep annotation separately gated:** candidate recruitment does not authorize annotation. Formal v2 approval/effective date, preregistration, role/access verification, and the separate annotation authorization remain prerequisites. Phase 10 remains blocked by its independent gates.

## 11. Remaining owner decisions

1. Role appointments and candidate identification are currently deferred by the 2026-12-04 Group 3 owner decision. If that deferral is later lifted and prerequisites are met, appoint a recruitment contact and a different identity custodian only after selection review and explicit acceptance.
2. Implement and independently verify the owner-approved-in-principle separation of the identity custodian from the coordinator, system administrator, and backup/recovery operator. Decide any additional role overlaps not already covered by an owner decision.
3. Storage selection is **DEFERRED under B1** until institutional storage availability and local safeguards can be evaluated. Do not select or configure a location. Any later proposal must address the approved minimum-access policy and be separately approved.
4. Approve the exact candidate fields, candidate-reference approach, identity-mapping location, and access list, including administrator and backup access.
5. Preserve and operationalize the six approved B3 decisions. Decisions 1–5 were recorded on 2026-12-04; Decision 6 is separately approved, with no approval date recorded here. Decision 4 defines formal purpose end; evidence of formal closure, conclusion of any approved review/appeal period, and consideration of applicable institutional retention requirements and legal holds remains to be specified. Decision 5 requires secure disposal of genuinely non-identifying coded assessment records after both the research project and formal verification period are complete, subject to applicable institutional retention requirements and legal holds, with no indefinite-retention default. Decision 6 requires a documented closure attestation by the responsible authorized role, supported by dated evidence, before treating relevant periods as complete; the evidence and records must be independently reviewable, and deletion must not be initiated solely on informal judgment. The responsible role is not appointed. Resolve evidence of milestone completion and secure disposal, any applicable schedule details, verification of non-identifying status, and backup-copy handling. Approve retention/deletion rules for other record classes, including consent/withdrawal records, audit logs, and backups. No exact calendar duration is established and no processing or deletion is authorized.
6. Approve the candidate information sheet and detailed opt-in, correction, withdrawal, post-appointment, and publication-permission procedures. B5 is owner-attested as recorded above; signed evidence remains private and has not been independently verified. Do not infer any undisclosed authority, date, reference number, scope, or conditions, or treat the attestation as authorization for operational activity.
7. Role appointments, including an independent security verifier, are currently deferred. Before any future collection authorization, the verifier and owner-authorized approver must be separately designated under a later owner decision, and the verifier must review test evidence before the owner considers collection authorization.
8. Decide any cost/compensation, schedule, and support terms before they are offered to candidates.

## 12. Current decision and next action

**Verified:** the seven recruitment principles are owner-approved as of 2026-12-02; B1–B6 decisions are recorded as of 2026-12-04; B6 authorizes plan preparation only. The existing D: project tree has broad inherited access; role accounts and role-specific controls were not observed; audit and backup status remain unverified; no candidates are identified or appointed.

**Owner-approved policy:** B2 minimum-access boundaries; B3 minimum-retention principle, three class-specific policies, and Decisions 4–6 in §7; B4 consent/withdrawal principles. B5 status is **OWNER-ATTESTED — WRITTEN DETERMINATION HELD PRIVATELY**; the owner attests that institutional permission exists, signed evidence is not in the repository, and independent verification has not occurred. No undisclosed authority, date, reference number, scope, or conditions are inferred. **Proposed:** restricted candidate store separated from annotation data; a designated collector; a separate identity custodian and mapping; operational retention/deletion procedures; detailed consent/withdrawal workflow; and the security acceptance tests.

**Not authorized, deferred, or unimplemented:** candidate-information collection and outreach; candidate identification and role appointments; accounts, ACL changes, storage provisioning or selection; operational implementation and verification of the B3 policies and retention/deletion rules for other record classes; operational consent/withdrawal procedures; annotation, v2 freeze, and Phase 10. B6 authorizes planning only. No processing or deletion is authorized.

**Next owner actions:** resolve the deferred storage selection after the specified evaluation; define how evidence of the Decision 4 conditions will be recorded, determine remaining operational application details for the approved B3 policies, approve retention/deletion rules for other record classes, and approve detailed consent/withdrawal/post-appointment rules. Separately authorize any implementation before it occurs. B5 remains an owner attestation, not independent evidence verification or operational authorization; do not request or reproduce the private signed evidence here. Any later collection requires its own owner authorization after implementation and independent verification. Role appointments and candidate identification remain deferred. The recruitment-contact/identity-custodian separation remains **OWNER-APPROVED — 2026-12-02**; their separation from coordinator, system administrator, and backup/recovery operator is **APPROVED IN PRINCIPLE — 2026-12-04**, not implemented. Independent archive-destination selection remains separately deferred.

## 13. Future safeguard implementation and verification plan — B6 planning authorization only

### 13.1 Authority, approved constraints, and unresolved decisions

This section is the detailed plan prepared under B6. It authorizes planning only. No configuration, account creation, storage selection, role assignment, candidate contact, collection, deletion, or rehearsal is performed by this document. B1–B5 and the existing Groups 1–3 decisions remain authoritative.

Approved constraints: use the B2 minimum-access model; apply the three B3 policies in §7 and do not keep indefinite copies; follow the B4 consent/withdrawal principles; preserve the B5 owner-attested status without treating it as independent verification or inferring undisclosed details; keep the recruitment contact and identity custodian separate; and keep candidate identities out of annotation records by default. The owner-approved separations and role scopes in the role matrix remain subject to their stated feasibility and verification conditions.

Unresolved: storage location and access method; exact fields and candidate-reference profile; role appointments and access list; emergency-access procedure; operational application and evidence for the six approved B3 decisions; confirmation that both coded-record retention periods are complete; secure-disposal procedure and any applicable schedule details; rules for other record classes; applicable institutional requirements/legal holds; backup expiry and deletion verification; detailed information sheet and correction/withdrawal/post-appointment handling; feasible encryption/audit/backup controls; independent archive and audit destinations; and named independent verification responsibility. No alternatives are selected here.

### 13.2 Storage evaluation criteria — no destination selected

After the owner authorizes the evaluation, assess any institutional option and any local option against the same evidence checklist. The B5 owner attestation does not establish undisclosed requirements or conditions and has not been independently verified. This plan does not assume an institutional account, subscription, platform, or Windows capability is available. Evaluate:

- Whether the proposed location is permitted for the candidate-information classes and consistent with applicable institutional requirements; do not invent or infer terms of the privately held B5 evidence.
- Separate, enforceable access for the candidate response register and the more restricted identity-to-role mapping; no default access for reviewers, adjudicator, coordinator, or annotation tooling.
- Administrative, backup, emergency, and identity-custody access; auditability and any administrator override/residual risk.
- Verified encryption at rest and in transit, key custody/recovery where relevant, independently preserved audit evidence, protected backup, restore testing, and deletion/expiry behavior.
- Ability to meet approved retention, deletion, legal-hold, correction, withdrawal, and post-appointment rules, including backup copies.
- A test environment or harmless-fixture method, evidence export, incident/recovery process, and ongoing support/ownership.

**Existing evidence:** B1 defers storage selection; the existing project tree has broad inherited access and is not an acceptable candidate-information store in its observed state; no restricted location is configured. B5 is owner-attested, but signed evidence is private, absent from the repository, and not independently verified; no authority, date, reference number, scope, or conditions are recorded here. **Required future evidence:** a documented comparison of actual candidate options and their controls, plus owner decision. **Unresolved owner decision:** which location/access method, if any, to approve after evaluation. **Implementation prerequisite:** applicable institutional requirements must be resolved without inferring undisclosed B5 details, decision-specific retention/access rules must be completed, and implementation must be separately authorized. **Independent verification:** inspect effective configuration and test the selected control boundary using only synthetic data before any collection is considered.

#### Cross-control evidence register

| Proposed control | Existing evidence | Required future evidence | Unresolved owner decision | Implementation prerequisite | Independent verification requirement |
|---|---|---|---|---|---|
| Candidate register and separate identity mapping | Existing project tree has broad inherited access; no candidate store or mapping is configured; no candidates are identified. | Approved field/reference contract, two distinct store boundaries, access/export evidence, synthetic identity-separation test. | Exact fields/reference profile and approved location(s); storage selection remains deferred under B1. | B5 is owner-attested but not independently verified; do not infer undisclosed terms. Also requires B1 evaluation/decision, implementation of approved B3 rules, remaining retention decisions, approved access rules, and separate implementation authorization. | Prove test identities can access only their authorized store; inspect sample exports/logs for identity leakage. |
| Minimum access and role boundaries | B2 policy approved; roles are unappointed; the local CLI does not enforce identity or filesystem permissions. | Role/account/group list, effective permissions, audit events, emergency-access evidence, allow/deny tests. | Named role holders, final access list, emergency-access procedure. | Approved appointments and feasibility assessment; authorized provisioning scope. | Read-only review of effective access plus positive/negative sign-in tests under distinct test identities. |
| Storage/platform feasibility | D: is NTFS; broad inherited root access is observed; no candidate store is configured. | Option comparison against institutional requirements, effective ACL design, supported-control evidence, residual-risk statement. | Platform and location after evaluation; do not select now. | B5 is owner-attested; signed evidence is not in the repository and has not been independently verified. Also requires B1 evaluation, owner approval, and separate implementation authorization. | Independently inspect the chosen test scope and verify its actual access behavior. |
| Encryption/device protection | Device Encryption feature is available on some Home devices, but this device's eligibility and D: status are **UNVERIFIED**; no archive/provider is selected. | Machine-specific volume status, actual selected-store at-rest and transit settings, key recovery evidence without secrets. | Required encryption/key model and key custodian. | Approved destination and key responsibilities; implementation authorization. | Inspect configuration and validate harmless transport/recovery evidence; missing or inaccessible state is not a pass. |
| Audit and privileged access | Security log observed enabled, 20 MiB, `retention=false`, `autoBackup=false`; effective audit policy/SACLs and independent preservation are **UNVERIFIED**. | Approved event set, effective policy/SACL, correlated allow/deny events, protected separate export and integrity evidence. | Event scope, custodian, review/retention rules, emergency-access details, independent log boundary. | Retention decisions, role appointment, approved destination, and separate authorization. | Correlate expected synthetic actions to logs and verify ordinary roles cannot change preserved evidence. |
| Backup, recovery, and deletion propagation | `wbadmin.exe`/`vssadmin.exe` are present; backup catalog/destination, VSS inventory, and recovery are **UNVERIFIED**. | Approved destination/cadence/expiry, successful quarantined restore, manifest/access/encryption/audit comparison, deletion-propagation evidence. | Backup location/operator, schedule, retention and expiry/deletion behavior. | B1/B3 policy implementation and remaining backup/expiry decisions, role appointment, approved scope, separate implementation authorization. | Independently repeat a harmless restore and verify approved expiry/deletion behavior across copies. |
| Consent, correction, withdrawal, retention | B3 policies for three record classes and B4 consent/withdrawal principles are approved; operational details and rules for other record classes remain pending. | Approved application rules and synthetic workflow results, including access revocation and backup expiry. | Operational criteria, other class-specific schedules, evidence retained, legal-hold branch, and post-appointment treatment. | B5 owner attestation is not independent verification; detailed procedures still require later owner approval. No real records during tests. | Review test script/results against approved rules; confirm no personal data or unapproved retention. |
| Independent verification | Verification scope/report form approved in principle; verifier not appointed and no implementation evidence exists. | Dated report with findings, evidence references, scope, limitations, failed/inconclusive cases, and residual risk. | Verifier appointment and final sign-off authority/sequence. | Controls implemented under separate authorization; relevant evidence made available read-only. | Verifier must be independent of configuration being tested and must not receive candidate identities by default. |

### 13.3 Proposed identity separation and minimum-access architecture

The proposed architecture has two logically and permission-separated stores, subject to later approval and feasibility:

1. **Candidate response register:** indexed by a non-identifying candidate reference; limited to the minimum fields later approved for contact, response, qualification/conflict summary, consent/withdrawal state, and selection outcome.
2. **Identity mapping:** separately restricted mapping from candidate reference to identity/contact details and, only after explicit acceptance and appointment, a reviewer pseudonym or other approved role identifier.

Selection decision-makers receive coded references and minimized summaries. The coordinator, reviewers, adjudicator, and annotation tooling receive no candidate identities by default. The recruitment contact and identity custodian are different people. Administrator and backup access are restricted and audited; emergency access requires explicit owner approval. No candidate reference format, data schema, repository, or account is created by this plan.

### 13.4 Proposed role and permission matrix — roles remain unassigned

| Role | Minimum proposed access if later approved | Excluded by default / constraint | Status |
|---|---|---|---|
| Recruitment contact | Minimum contact and response fields needed for the separately authorized recruitment task | No identity-map administration; separate from identity custodian; no access to annotation judgments by default | NOT APPOINTED; no outreach/collection authorized |
| Identity custodian | Identity mapping and approved correction/withdrawal actions | Separate from recruitment contact; no annotation judgment role; approved separation from coordinator, system administrator, and backup/recovery operator | NOT APPOINTED; no mapping store |
| Selection decision-makers | Coded references and minimized summaries | Candidate identity not provided by default; any exception needs explicit owner approval and documented need | NOT APPOINTED; selection process not active |
| Coordinator, reviewers, adjudicator, annotation tools | No candidate identity or contact data by default | No access to either candidate store under the approved default | No candidate access provisioned |
| System administrator | Only technical administration necessary for an approved configuration; privileged access restricted and audited | No routine candidate-record viewing; administrator capability is a residual risk and is not technically erased by NTFS ACLs | No account/control configured for this purpose |
| Backup/recovery operator | Scoped backup/restore access required by a separately approved procedure | Restricted and audited; identity custodian separation approved in principle; no routine use of restored content | No destination or operator identified |
| Emergency access holder | Only the narrowly approved emergency access path | Each use requires explicit owner approval and must be logged and reviewed | No procedure or person approved |
| Independent verifier | Read-only access to relevant test objects and evidence | No configuration or candidate identity access by default | No verifier appointed or provisioned |

No person is appointed by a role label in this matrix. The existing owner-approved appointment, conflict-review, and explicit-acceptance process applies if a later separate decision authorizes appointments.

### 13.5 Windows 11 Home/NTFS feasibility and limitations

**Existing evidence:** D: is NTFS. The project tree was observed with inherited `Authenticated Users: Modify` and `BUILTIN\\Users: Read & Execute`; existing controls do not isolate candidate data. The local CLI does not authenticate users or enforce role-based filesystem authorization. Windows 11 Home/NTFS was approved only as a conditional fallback/planning subject. The encryption/audit/backup report classifies D: encryption, device eligibility, effective audit policy/SACLs, backup catalog/destination, and VSS inventory as **UNVERIFIED**. The Security event channel was observed enabled with a 20 MiB limit, `retention=false`, and `autoBackup=false`; this does not establish durable audit preservation. `wbadmin.exe` and `vssadmin.exe` are present, but configured backups/recovery are not verified.

Windows administrators can take ownership or change NTFS ACLs, so NTFS alone cannot establish protection from a privileged local administrator. Existing root/project ACLs must not be changed under this plan. Do not assume that separate local accounts, non-elevated sessions, audit settings, volume encryption, backup services, or independent preservation meet the requirements; each needs machine-specific evidence. If a future feasibility assessment cannot demonstrate the approved minimum access and residual-risk acceptance, do not implement the local fallback; return to the owner for a separate decision. This does not reopen the independent archive-destination deferral.

**Future evidence:** machine/account capability assessment; proposed new-root inheritance and effective ACL design; allow/deny sign-in tests for each authorized role; administrator and backup residual-risk documentation; and independent verification. **Prerequisites:** decisions under B1/B3, the B5 owner-attested permission status (not independently verified and not authorization), and separate implementation authorization. **Independent verification:** inspect effective ACLs, inheritance, group membership, and actual access outcomes from separate role contexts, without exposing credentials or changing existing project permissions.

### 13.6 Encryption and device-protection verification

Do not infer encryption from Windows edition, volume type, a control-panel label, or installed tools. Before any future use, an authorized administrator would need to collect non-secret evidence of device-encryption eligibility and actual OS/data-volume protection state, encryption method/progress, and any applicable key-recovery test. Do not record recovery keys or secrets. If storage is remote, verify actual at-rest and secure-transfer settings for the exact approved service; if a key-managed design is proposed, resolve key custodian, recovery, rotation, and separation before configuration. No source or destination encryption is currently established by the available verification report.

**Required evidence:** timestamped status/configuration evidence with secrets redacted; proof a harmless test object is protected at rest and transferred over the approved secure channel; and a recovery demonstration using non-sensitive test data if applicable. **Unresolved decisions:** required encryption/key model and custodian. **Prerequisites:** approved destination and access design, assigned technical roles, applicable institutional requirements without inferring undisclosed B5 details, and separate implementation authorization. **Independent verification:** read-only examination of settings and evidence plus a harmless recovery/transport test; failure or inaccessible status is not a pass.

### 13.7 Audit logging, privileged access, and independent preservation

Plan for the minimum audit events required by the approved process: allowed and denied reads/writes; ACL or access-list changes; identity-map access; emergency access; administrator/backup actions; exports; correction/withdrawal handling; deletion and backup expiry; and restoration. The exact event set, audit custodian, review schedule, retention, and independent destination remain unresolved. Local Security-log availability alone is not independent preservation. The prior observed 20 MiB log size, `retention=false`, and `autoBackup=false` do not establish adequate retention or protected export.

**Existing evidence:** effective audit policy and project SACL state are unverified; no independent log destination or custodian is verified. **Required future evidence:** approved event scope; effective policy/SACL exports for the new approved location only; harmless positive/negative events correlated with expected logs; export/integrity evidence in a separately controlled destination; and access tests proving ordinary roles cannot alter the preserved evidence. **Prerequisites:** retention/legal-hold decision, audit custodian appointment, location/access decision, and separate authorization. **Independent verification:** dated read-only report mapping each expected event to observed evidence and documenting gaps; do not claim completeness from an enabled channel alone.

Privileged administrator and backup access must be restricted and audited under B2. The exact emergency-access process requires explicit owner approval. A local administrator's technical ability to change ACLs is a residual risk; do not describe an ACL test as proof against an administrator who controls the machine.

### 13.8 Backup, recovery, and deletion propagation

No backup destination, schedule, retention, or recovery capability is verified. `wbadmin`/`vssadmin` presence is not proof of a configured backup, and inaccessible catalog/VSS queries remain unverified. Do not select or configure a backup target under this plan. Any future backup must preserve the same access restrictions as its source, be subject to approved expiry/deletion rules, and be separated from routine candidate access to the extent later approved and feasible.

**Required future evidence:** owner-approved backup destination and operator; access/encryption/audit evidence; an approved cadence and expiry policy; a harmless restore into quarantine; restoration manifest comparison; access-control validation; and proof that correction, withdrawal, and approved deletion/expiry behavior propagates across working copies, exports, temporary files, backups, and restored copies. **Unresolved owner decisions:** evidence of B3 purpose-end and project/formal-verification completion; secure-disposal procedure and any applicable schedule details; rules for other record classes, legal-hold application, backup expiry, and responsibility for confirming propagation. **Prerequisites:** B1 and B3 implementation details, the B5 owner-attested status (not independently verified and not authorization), role appointments, and separate implementation authorization. **Independent verification:** repeat restore and deletion-propagation tests on synthetic records, compare pre/post inventories, inspect access boundaries, and issue a dated report. Do not delete actual data under this plan.

### 13.9 Harmless positive and negative access-test design

Only after a separate implementation authorization, create synthetic test identities and dummy records in the authorized test location; never use real candidates, real contact information, or production records. The test matrix should include:

| Test | Positive case | Negative case | Expected evidence |
|---|---|---|---|
| Candidate register | Authorized recruitment-contact test identity reads/writes only approved test fields | Reviewer, adjudicator, coordinator, and unrelated user denied | Identity used, resource, operation, timestamp, allow/deny result, matching audit event |
| Identity map | Test identity custodian reads/updates a dummy mapping under approved action | Recruitment contact, selection decision-maker, reviewers, and backup operator denied unless a separately approved task requires access | Separate path/resource, effective ACL, access result, audit event |
| Coded selection view | Selection test identity sees reference/minimized summary | Identity/contact fields are absent from export/view | Redacted test fixture and field-level comparison |
| Admin/backup boundary | Authorized admin/backup test role performs only approved technical action | Routine access to plaintext candidate contents is denied where the design claims that; unauthorized changes denied/logged | Role context, effective access result, audit event, residual privilege documented |
| Emergency route | No access unless an explicit owner-authorized test case exists | Default emergency access denied | Owner authorization reference, access log and review evidence if a later approved test is performed |

All test outcomes are evidence, not authorization for real records. A failed or unlogged denial test blocks progression; an inaccessible check is **UNVERIFIED**, not a pass.

### 13.10 Correction, withdrawal, access-revocation, and backup-expiry rehearsal

After operational procedures for applying the approved B3 policies, remaining class-specific retention decisions, detailed B4 rules, and applicable institutional requirements are approved, define a synthetic case with unrelated dummy identifiers in the response register and identity map. Rehearse: (a) correction request and traceable correction without exposing identity to annotation roles; (b) participant withdrawal separately from any record-level withdrawal; (c) stop-contact handling and access revocation; (d) application of the approved future-analysis exclusion rule if applicable; (e) retention/deletion handling per approved class policy, including a legal-hold branch only if approved; (f) backup expiry and restored-copy handling; and (g) minimal audit evidence that does not reproduce deleted personal details.

The approved B3 Decision 4 conditions must be reflected in any later procedure; the evidence used to confirm formal closure, conclusion of any approved review/appeal period, and consideration of applicable institutional retention requirements and legal holds remains to be specified. Under Decision 5, coded assessment records are securely disposed of after both the research project and formal verification period are complete, subject to applicable institutional retention requirements and legal holds, with no indefinite-retention default. The secure-disposal procedure, any applicable schedule details, treatment of other classes, evidence retained, legal-hold handling, and backup expiry require further approval. Do not create withdrawal cases or execute deletion during planning. **Required evidence:** scripted synthetic test specification, before/after test inventories, access revocation results, backup/restore/expiry results, and independent review. **Prerequisites:** operational procedures for applying B3, remaining class-specific retention/deletion decisions, detailed post-appointment and correction/withdrawal policies, and separate execution authorization.

### 13.11 Independent verifier evidence package

The verifier must be separately appointed and receive read-only, scope-limited access to relevant synthetic test objects and configuration evidence. The package should contain: approved control requirement and version; system/volume and storage identity sufficient to identify scope without secrets; role/access matrix; effective permissions and inheritance evidence; encryption status; audit policy/SACL and correlated test events; privileged-access and emergency-access evidence; backup destination/retention configuration once approved; synthetic restore and deletion-propagation results; failed/inconclusive tests; and limitations/residual risks. The verifier produces a dated report with findings, evidence references, scope, method, limitations, and pass/fail/inconclusive conclusions. No verifier is appointed; no evidence package is currently available. The verifier must not configure the controls being reviewed, consistent with existing role-separation decisions.

### 13.12 Dependencies, approval checkpoints, risks, and future sequence

1. Preserve the B5 owner-attested status: institutional permission is attested, signed evidence is private and not in the repository, and independent verification is not represented. Do not request or disclose confidential evidence or infer its authority, date, reference number, scope, or conditions under this plan.
2. Resolve B1 storage evaluation and separately approve a destination/access approach. Do not change the independent archive-destination deferral.
3. Approve candidate data fields/reference profile, the exact access list, emergency-access procedure, evidence/operational procedures for applying the six approved B3 decisions, secure-disposal procedure and any applicable schedule details for coded records, retention/deletion/legal-hold/backup-expiry rules for remaining record classes, and detailed correction/withdrawal/post-appointment and information-sheet requirements.
4. Confirm feasibility and residual-risk acceptability for required role separation; appoint authorized roles only through the approved selection, conflict review, and explicit-acceptance process, after candidate-information prerequisites permit it.
5. Review this plan and approve a separate, bounded implementation authorization that names scope, roles, location, change limits, test environment, rollback, and evidence requirements. Until then, no configuration or dummy-record execution occurs.
6. If authorized, implement only in the approved new location/test scope; preserve the existing project tree and historical records. Capture configuration before/after and rollback evidence.
7. Run the positive/negative and rehearsal tests using synthetic records only; remediate failures under the approved change scope.
8. Obtain the independent verifier's dated report. Resolve failures and inconclusive requirements; do not treat missing access or absent output as success.
9. Only after controls pass, decisions are complete, and evidence is reviewed may the owner consider a separate authorization for candidate-information collection. This plan grants no such authorization.

Risks of premature implementation include collecting or exposing personal data before the institution's requirements are known; access wider than B2 permits; undefined backup copies that cannot meet later deletion rules; confusing policy approval with actual control; assuming Windows Home or NTFS provides encryption/audit/administrator resistance; and allowing test evidence to be mistaken for collection authorization.

### 13.13 Acceptance criteria

**Before any future implementation authorization:** preserve the B5 status as owner-attested, with signed evidence held privately and not independently verified; do not infer undisclosed details or treat the attestation as authorization. B1 evaluation must be completed and storage/access decision explicitly approved; data fields and identity separation approved; operational evidence and secure-disposal procedure for the six approved B3 decisions, any applicable coded-record schedule details, and retention/deletion/legal-hold/backup-expiry rules for remaining record classes resolved; B4 information sheet and detailed consent/correction/withdrawal/post-appointment process approved; roles and separations assessed with authorized appointments as permitted; emergency access and privileged access defined; implementation/test scope and rollback approved. Any item still undecided blocks implementation authorization.

**Before any later collection authorization:** implementation has been separately authorized and completed within scope; effective access tests prove B2 boundaries; encryption/device protection evidence is adequate for the selected design; audit policy/SACL and independent preservation tests pass; backup, recovery, and deletion-propagation tests pass against approved rules; synthetic correction/withdrawal and access-revocation rehearsals pass; independent verifier issues a satisfactory dated report with scope and limitations; outstanding failures/inconclusive results are resolved; and the owner issues a distinct written collection authorization. This criterion does not itself authorize collection.

**Status:** B6 planning authorized only. No implementation, control configuration, synthetic test execution, outreach, collection, deletion, or Phase 10 work is authorized or claimed completed.

