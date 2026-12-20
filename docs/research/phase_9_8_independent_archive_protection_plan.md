# Phase 9.8 Independent Archive Protection Plan

**Project:** NeuroGraph-RAG  
**Prepared:** 2026-12-03  
**Status:** Proposed; no destination selected, no service availability verified, and no archive configured. Group 3 policy directions partially approved 2026-12-04; no operational execution authorized.  
**Owner decision:** Windows 11 Home and NTFS conditionally approved on 2026-12-02, subject to independent archive protection, encryption verification, audit verification, and backup/recovery verification.

This plan specifies a future archive workflow for prospective frozen reviewer submissions and adjudication records. It does not authorize implementation, data movement or upload, candidate-information collection, v2 approval/freeze, annotation, or Phase 10. Historical submissions and frozen snapshots remain unchanged.

**Group 3 policy status — 2026-12-04:** reviewer isolation until both submissions are frozen; a separate freeze operator creates snapshots/inventories after reviewer attestations; coordinator access is post-freeze and reconciliation-limited; adjudicator access follows independent verification of both freezes and is limited to approved frozen packages/comparison materials; verifier access is read-only and limited to relevant evidence/test objects. A dated verifier report must include findings, evidence references, scope, and limitations. The owner approved in principle the stated separation rules, owner closure authority, and proposed sign-off sequence. Windows 11 Home/NTFS enforcement and verification may be planned only. These policy decisions do not configure controls or authorize any operation. Archive destination selection remains deferred under the 2026-12-03 owner decision.

## 1. Decision status and verified baseline

### Owner-approved condition

Windows 11 Home/NTFS is approved only as a conditional fallback. The four conditions above are prerequisites, not verified controls. The owner has not selected an archive service, subscription, account, region, encryption key, retention period, or operator.

### Project and machine facts

- `docs/research/phase_9_8_windows_access_readiness.md` documents inherited `Authenticated Users: Modify` on the D: project tree and no effective reviewer isolation. This existing tree is not an archive boundary.
- The preflight found no role accounts, audit policy/SACL confirmation, or backup/recovery proof. D: encryption status was not verified from the non-elevated session.
- Institution-managed restricted storage has been recorded as unavailable or unconfirmed. No cloud account or storage subscription has been verified.
- The local CLI does not authenticate users, freeze records, create archive inventories, or enforce archive access.

Do not store an archive copy in a second folder on D: and call it independent. Independence here means a separate administrative/security boundary, credentials not available to ordinary users or the local machine administrator, immutable retention for approved archive objects, and independently retained logs and recovery copies.

## 2. Proposed archive model

Create two separately controlled storage functions after owner approval:

1. **Immutable research archive:** versioned, create-only archive of each verified reviewer freeze, adjudication freeze, signed inventory, and necessary provenance manifests. Keep Reviewer A and Reviewer B packages in separate namespaces; do not expose either to the other reviewer or adjudicator until both freeze attestations pass. Grant the adjudicator read access only after the recorded two-freeze gate.
2. **Independent backup/recovery copy:** a separate protected destination or account boundary for recovering archive objects and required operational records. It must not share the same local disk, single administrator credential, or sole control plane as the primary archive.

Do not put candidate identities or contact details in the annotation archive. Candidate-information collection remains unauthorized and is governed separately by `phase_9_8_candidate_information_governance.md`. Any future identity data needs its separately approved access, retention, and storage rules.

## 3. Suitable external destination options

No option below is claimed to be available or selected. The owner must confirm eligibility, cost/subscription, data location, institutional requirements, and account control.

| Option | Suitability | Limitations and verification required |
|---|---|---|
| Institution-managed research storage with immutable retention, separate administrators, audit export, and approved backup | **Preferred if later confirmed available.** It can align custody with institutional identity, policy, and support. | Current records say such a service is unavailable or unconfirmed. Verify actual WORM/retention-lock behavior, audit export and retention, access roles, encryption, recovery, and institutional authorization; ordinary shared-drive permissions alone are insufficient. |
| Cloud object storage in a dedicated owner-controlled account/tenant with object versioning and locked WORM retention | **Strong candidate** if the owner approves the provider and establishes separate administration. Examples with documented immutability features include AWS S3 Object Lock and Azure Blob immutable storage. AWS documents Compliance mode as preventing overwrite/delete of a protected object version, even by the account root, for its retention period; Azure documents locked time-based retention as WORM protection. [AWS Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html), [Azure immutable Blob storage](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview) | These features require deliberate configuration, versioning, access-policy design, and a retention duration. Retention lock can be difficult or impossible to shorten or remove. Do not create a production lock until the owner approves the exact retention rule. No account, subscription, tenant, policy, or capability is verified for this project. |
| Independent managed backup/archive service with immutable retention and a separate administrative plane | **Possible** when its contract provides object-level write/delete protection, exportable audit evidence, encryption details, and test restores. | Product names and features vary; verify service-specific behavior rather than relying on marketing terms such as “immutable” or “air-gapped.” No service is selected or confirmed. |
| Encrypted offline/removable medium under separate physical custody | **Supplemental recovery copy only**, if the device provides verified encryption and write protection and custody is separately controlled. | Windows Home does not include BitLocker Drive Encryption or built-in EFS file/folder encryption; Device Encryption is conditional and D: status is unverified. A drive connected to the same machine may be readable or alterable by its administrator. No hardware-encrypted device is known to be available. |

The preferred technical pattern is a dedicated provider account/tenant with locked object retention, separate archive and audit-log administration, and a second backup boundary. It is a recommendation, not an owner-selected product or configured solution. Public provider documentation describes features, not this project's configuration or compliance status.

## 4. Archive creation and chain of custody

After a separate freeze authorization and only after prospective submissions exist:

1. Reviewer A and Reviewer B each designate the final records before comparison and close their live workspaces. Preserve all originals and revisions.
2. A freeze operator creates a read-only local snapshot for each reviewer under the approved process. The operator records package ID, reviewer pseudonym, guideline/input release IDs, file list, freeze time, and source location. Do not include real-person identity mapping.
3. An independent verifier checks the local package against the declared file set and source manifests. The verifier and operator must be separately identified roles; neither is appointed by this plan.
4. Generate a relative-path/size/SHA-256 inventory and sign or otherwise independently protect the inventory. No hashes are calculated by this plan. Store the inventory with the archive package and a second independently protected integrity record.
5. The archive operator uploads each package under a unique, non-overwriting key/prefix through an approved encrypted channel. Set a version-level or container/bucket default retention lock before upload, and verify the lock was applied to each exact object version. Do not reuse keys or overwrite objects; corrections become new, linked versions with a reason.
6. Read back package metadata and download a verification copy into a quarantine/test area. Recompute the inventory and compare file list, sizes, hashes, and signature to the approved local manifest. Record the provider object/version IDs and retention mode/expiry.
7. A separate verifier confirms the archived copy is independently readable, protected from ordinary administrator deletion, has the intended encryption and access settings, and has an intact inventory. Keep a signed verification report in the separate audit archive.
8. Repeat independently for Reviewer B. Do not grant adjudicator access until both archive verifications and both reviewer freeze records are complete.
9. After adjudication and separate adjudication freeze authorization, create and verify a distinct adjudication archive package. Do not modify either reviewer archive.

For AWS S3, Object Lock requires versioning; compliance mode protects an object version during its retention period, but a new version can still be created under the same key. Therefore, restrict writes, record exact version IDs, use unique object keys, and verify retention on every version. Once Object Lock is enabled on a bucket, AWS documents that it cannot be disabled or versioning suspended. [AWS Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html), [Object Lock considerations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)

For Azure Blob Storage, locked time-based policies cannot be shortened or removed under the documented locked policy; apply a test policy in a non-production test account first and require owner-approved retention before locking production objects. [Azure immutable storage](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview)

## 5. Integrity verification

The future evidence package should contain:

- A canonical manifest naming all expected relative file paths, byte sizes, SHA-256 values, package ID, cohort/reviewer pseudonym, applicable guideline/input versions, freeze timestamp, and inventory schema/version.
- An independent signature or equivalent protected reference for the manifest. Keep signing keys separate from the archive write credential; the key custodian must be appointed and approved.
- Provider object IDs/version IDs, locked-retention status and expiry/hold metadata, upload receipts, secure-transfer evidence, and immutable-policy configuration exports.
- A read-back verification record: download from the destination to a quarantine path, recompute all file hashes, compare against the signed manifest, verify no omitted/extra objects, and log the verifier/time/result.
- A separate archive and audit-log copy of the manifest/signature and verification report. Do not keep the only manifest beside mutable source data.

Any mismatch, missing file, invalid signature, or absent retention lock is a failed archive. Do not release the package to comparison/adjudication; preserve the source snapshot, quarantine the destination object, investigate, and create a new versioned archive only after authorized correction. Never silently repair or overwrite the frozen source.

## 6. Encryption verification

### At rest

- Verify the source workspace volume's actual encryption state before data is staged. Windows Home Device Encryption may be available on compatible hardware, but it is not guaranteed; the current D: status is unverified. Do not rely on EFS, which is unavailable in Windows Home.
- Verify the selected archive provider's documented and actual at-rest encryption setting for the exact storage account/container/bucket. Check whether provider-managed keys or customer-managed keys are used; owner must decide key custody and recovery. Do not infer encryption from a generic provider default without configuration evidence.
- If client-side encryption is chosen, verify encryption occurs before transfer, keys are held outside the source PC and archive-write account, and recovery has been tested with dummy data. This does not protect plaintext while it is present on a machine administrator's device.

### In transit

- Require HTTPS/TLS for all upload, download, management, and API calls; reject plain HTTP. Capture configuration and connection evidence from the approved client/tool. AWS documents TLS support and notes HTTP may be accepted unless policy restricts it; Azure recommends requiring secure transfer and a minimum TLS version. [AWS encryption and transport](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryption.html), [Azure secure storage](https://learn.microsoft.com/en-us/azure/storage/common/secure-storage)
- Verify the archive credential is short-lived or otherwise protected, least-privilege, and not written to repository files, scripts, shell history, shared Windows profiles, or a persistent token cache accessible to local administrators.
- No encryption is configured or verified by this plan.

## 7. Access independent of ordinary local administrators

The goal is to keep archive control credentials and archived versions outside the authority of ordinary local Windows administrators. Proposed controls:

- Use a separate organization/provider account/tenant, independent administrative identities, MFA, and a distinct archive administrator. Do not use the Windows local administrator account as cloud tenant owner or store cloud root credentials on the workstation.
- Give the freeze/archive operator create-only or narrowly scoped upload permissions, not permission to delete objects, shorten retention, alter identity policy, or change audit retention. Give the verifier read/metadata access only. Keep retention-policy and key administration under separate approved roles.
- Use locked WORM retention for protected versions, and separately constrain creation of new versions/markers. Keep reviewer identities without archive credentials. The adjudicator receives read access only after both verified freezes.
- Perform upload from a separately administered, patched transfer host or controlled upload service where feasible. Do not sync the archive to the project PC. If the current Windows machine uploads plaintext using credentials available on that machine, its local administrator may be able to read the plaintext or capture the session; an external archive protects the stored copy from deletion but does not make the source PC confidential from its administrator.
- If no separate transfer host/service exists, the owner must explicitly accept the residual local-admin exposure before any transfer. Do not represent WORM as confidentiality protection.

This model reduces local administrator control over archived copies only if credentials, management plane, logs, and keys are truly separate. No such identities or access controls currently exist.

## 8. Independent audit-log preservation

Store archive administration and data-access logs in a separate account/tenant or separately administered immutable log destination. Log at minimum: successful and denied reads/downloads, writes/uploads, deletes/overwrite attempts, object-version creation, retention changes, policy/ACL changes, key access/rotation, credential changes, archive access grants/revocations, and recovery actions.

- For AWS candidates, configure CloudTrail data and management events for the archive, enable log-file integrity validation, and send logs/digests to a separate protected destination. AWS states digest files permit later validation for modification/deletion; enabling validation alone does not perform the validation. [CloudTrail log integrity validation](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html)
- For Azure candidates, export Activity Logs and relevant resource/data-plane logs to the separately protected destination. Microsoft notes that Azure resource logs must be persistently stored by the customer where needed; verify export and retention rather than assuming provider defaults. [Azure immutable storage logging overview](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview)
- Assign a log custodian and an independent reviewer; neither is appointed. Verify event coverage and integrity with harmless test actions and retain the validation result in the independent archive.

The archive and log store must not share a single credential capable of disabling protection and deleting both. No logs or destinations are configured.

## 9. Proposed backup cadence and recovery testing

The following schedule is **proposed and pending owner approval**; it is not an approved retention period:

- **During future active annotation:** daily encrypted, versioned incremental backup of each live reviewer workspace to a separate protected backup boundary. Keep reviewer streams isolated. This does not authorize annotation now.
- **At each verified reviewer freeze:** immediate event-driven immutable archive and independent backup copy of the full package, manifest, and verification report, before comparison or adjudicator release.
- **After adjudication/finalization:** event-driven archive of the separate adjudication result, history, inventory, and sign-off package.
- **Recovery tests:** one restore test before first real workflow use; then quarterly and after any material storage, encryption, ACL, identity, or backup-policy change. Restore to quarantine/test location, never over a frozen original.
- **Retention/deletion:** owner must set periods and legal-hold rules before enabling retention lock. No duration is proposed as an established fact. Locked WORM policy may be irreversible for its duration.

For every restore test, verify object list, size/hash manifest, encryption state, ACL/role separation, audit/log linkage, and that the restored copy remains distinct from the frozen original. Document recovery time and failures. Failure blocks workflow use until remediated and retested.

## 10. Proposed responsibility assignments (all positions unassigned)

| Function | Required responsibility | Proposed separation |
|---|---|---|
| Freeze operator | Create each prospective snapshot and inventory after reviewer close attestation. | Separate from reviewers and adjudicator workflow; no comparison before both freezes; appointment pending. |
| Archive operator | Upload approved package with scoped create-only credentials and capture object/version references. | Separate from archive/retention administrator; appointment pending. |
| Independent verifier | Read-only verification of relevant evidence/test objects; verify source snapshot, manifest, upload/read-back, WORM state, encryption, and access tests only if separately authorized. Produce a dated report with findings, evidence references, scope, and limitations. | Separation from configurators beyond archive operator approved in principle 2026-12-04; appointment and provisioning pending. |
| Archive administrator | Configure service account, access roles, WORM policy, and retention only after separate authorization. | Separation from ordinary Windows administrators and annotation roles approved in principle 2026-12-04; appointment pending. |
| Key custodian | Control customer-managed/client-side key access and recovery, if selected. | Separate from archive write account; appointment pending. |
| Audit-log custodian | Preserve and review independent logs/digests and alert on unauthorized access. | Separate from archive uploader; appointment pending. |
| Backup/recovery operator | Run proposed backup cadence and controlled restore tests. | Access and separation from key/archive roles require owner approval; appointment pending. |
| Owner/Phase 9.8 closure authority | Receive verification/sign-off materials and serve as governance-conflict escalation role under the proposed sequence. | Role and proposed sign-off sequence approved in principle 2026-12-04; no person appointed and no operational closure authorized. Archive destination remains deferred. |

Do not infer these assignments from reviewer pseudonyms, existing registries, or platform accounts.

## 11. Required evidence before research workflow proceeds

Keep this checklist **pending** until a future separately authorized test is complete:

- [ ] Owner-approved provider/destination, account owner, region/location, contract/subscription, and data-classification permission.
- [ ] Owner-approved and documented retention duration/legal hold. Do not enable irreversible locked mode before approval.
- [ ] Separate administrator, archive operator, verifier, key custodian, log custodian, and recovery operator assignments and role acceptance.
- [ ] Export showing object versioning and locked WORM retention; tests prove ordinary local administrators and upload roles cannot delete/overwrite protected versions or alter retention.
- [ ] Encryption-at-rest and secure-transfer evidence for both source and destination; key ownership/recovery evidence if customer-managed/client-side encryption is chosen.
- [ ] Credentials absent from source code, repository, shared local profile, and persistent caches; access is MFA-protected and least privilege.
- [ ] Independent audit export, integrity validation, denied/allowed event tests, and proof ordinary archive roles cannot alter logs.
- [ ] Successful backup and restore evidence from a separate boundary; restored file set and hashes match the signed manifest; ACL/encryption/audit settings are preserved.
- [ ] Independent verifier signs the full evidence report; owner records conditional platform requirements as passed for the approved scope.
- [ ] Separate authorization for prospective reviewer work, and separate authorization for v2 approval/freeze as applicable. No action here authorizes candidate-information collection.

Until all applicable evidence passes, the implementation readiness gate remains **NO-GO**. This plan does not satisfy the four owner conditions by itself.

## 12. Failure and rollback procedures

- **Destination unavailable or not independently administered:** stop; retain existing source data where it is; do not upload; select another approved destination.
- **Access or WORM test fails:** deny workflow advancement and adjudicator access; revoke temporary credentials; preserve logs; fix only under owner-approved change control; repeat the full test.
- **Hash/signature mismatch or incomplete package:** quarantine the external copy; retain the verified local snapshot unchanged; investigate. A correction creates a new package ID/version and new inventory. Never overwrite or silently repair the source or locked archive object.
- **Encryption/TLS failure or credential exposure:** stop transfer, revoke exposed credentials/keys as appropriate under the approved response plan, preserve independent logs, assess exposure, and resume only after verified remediation.
- **Backup/restore failure:** retain the primary archived object, do not delete source copies, suspend reliance on the failed backup, repair the separate boundary, and pass another restore test before workflow use.
- **Incorrect retention lock:** locked retention may not be shorten-able or removable. Stop and isolate the affected archive scope, preserve evidence, consult the provider's documented control path, and create a corrected new scope only after owner approval. Do not promise deletion or attempt to bypass the lock.
- **Rollback of test configuration:** only remove or revert test-only configuration before real data is uploaded and only through authorized administrators. For locked WORM tests, use a disposable test account/container and do not use production data. Never change historical repository data or ACLs as rollback.
- **Administrator or security incident:** stop transfer and access, preserve remote logs and object versions, notify owner and designated incident lead, and follow the separately approved incident/retention procedure. No incident lead is appointed.

## 13. Outstanding owner decisions and next action

Outstanding decisions include:

1. **Archive destination selection is DEFERRED by owner decision dated 2026-12-03.** Do not repeat the selection request while this deferral remains in force. If the owner later lifts it, destination eligibility and independent administration would require review.
2. Decide the retention duration/legal-hold policy before locking objects; decide separate archive/backup and audit-log retention.
3. Appoint archive operator, independent verifier, archive administrator, key custodian, log custodian, and recovery operator, with role separation.
4. Approve whether a separate transfer host is required and accept/reject any residual local-administrator exposure during upload.
5. Decide encryption requirements, key ownership/recovery, audit event set, proposed daily and event-driven cadence, and quarterly restore tests. The owner closure-authority role and proposed sign-off sequence are approved in principle; named signatories and operational sign-off remain pending.
6. Separately authorize any operational implementation and later authorize any workflow or candidate-information collection. Windows 11 Home/NTFS enforcement and verification is approved for planning only; no configuration or execution is authorized by this plan.

**Next required action:** continue only the approved planning work. Archive destination selection remains deferred. No destination, service, retention duration, personnel, or configured control is assumed here.

## 14. References

Project records:

- `docs/research/phase_9_8_windows_access_readiness.md`
- `docs/research/phase_9_8_windows_security_implementation_preflight.md`
- `docs/research/phase_9_8_v2_workspace_security_design.md`
- `docs/research/phase_9_8_execution_tracker.md`
- `docs/research/phase_9_8_owner_decision_record.md`

Official provider documentation for examples only:

- [AWS S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)
- [AWS Object Lock configuration](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-configure.html)
- [AWS S3 encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryption.html)
- [AWS S3 TLS/in-transit encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryptionInTransit.html)
- [AWS CloudTrail log-file integrity validation](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html)
- [Azure Blob immutable storage](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview)
- [Azure Storage security and encryption](https://learn.microsoft.com/en-us/azure/storage/common/secure-storage)
