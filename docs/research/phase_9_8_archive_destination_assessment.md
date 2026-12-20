# Phase 9.8 Archive Destination Assessment

**Project:** NeuroGraph-RAG  
**Assessment date:** 2026-12-03  
**Status:** Read-only assessment complete; destination selection deferred  
**Operational status:** No archive account, service, retention lock, or archive is configured

## 1. Decision summary

The reviewed project documentation does not identify an available AWS account, Azure tenant or subscription, or an independently appointed cloud administrator. This means availability is **not documented**; it does not establish that no such account exists outside the project records. Under the existing archive protection plan, destination selection should therefore be deferred until an owner can identify and verify an eligible, independently administered account and its administrator.

AWS S3 Object Lock and Azure Blob immutable storage both have documented WORM capabilities that could address part of the archive requirement. Their feature availability does not establish that either service is available, independently administered, correctly configured, affordable, or approved for this project. Neither is selected by this assessment.

## 2. Scope and evidence inspected

This assessment reviewed:

- `docs/research/phase_9_8_independent_archive_protection_plan.md`
- `docs/research/phase_9_8_owner_decision_record.md`
- `docs/research/phase_9_8_execution_tracker.md`

The project-documentation check searched Markdown files under `docs/` for references to AWS, Azure, S3, Blob Storage, cloud accounts, subscriptions, tenants, Object Lock, and immutable storage. No credentials, secret files, environment variables, cloud consoles, or cloud APIs were inspected. The search found capability references and examples, but no project account identifier, subscription/tenant designation, or named cloud administrator.

## 3. Requirements from the existing archive plan

The archive protection plan calls for a destination that provides:

1. An administrative/security boundary independent of the project workstation and ordinary local administrator accounts.
2. Immutable, version-specific preservation of frozen reviewer submissions, inventories, and later adjudication records.
3. Reviewer isolation, with adjudicator access released only after both reviewer freezes are verified.
4. Verified encryption at rest and secure transfer in transit, with key custody and recovery defined.
5. Audit records retained independently, including access, writes, policy changes, retention changes, and recovery actions.
6. A separately protected backup/recovery copy and a successful restore test.
7. Owner-approved retention, deletion, legal-hold, and expiry rules before an irreversible lock is configured.
8. Independent integrity verification using a manifest, read-back, and recorded object/version identifiers.

These are requirements for a future control design, not controls currently verified or configured. The plan does not authorize uploading any research data.

## 4. Provider comparison against the requirements

| Requirement | AWS S3 Object Lock | Azure Blob immutable storage | Project status / decision relevance |
|---|---|---|---|
| WORM preservation | Object Lock applies retention or legal holds to object versions. Compliance mode prevents deletion or overwrite of a protected version during retention, including by the account root. Governance mode can be bypassed by principals with the required permission. Versioning is required. | Immutable storage supports time-based retention and legal holds. A locked time-based policy cannot be shortened or removed; it can be extended. Version-level immutability depends on versioning configuration. | Both are technically plausible. The exact mode, scope, duration, versioning, and permitted new-version behavior need owner approval and configuration evidence. |
| Independent administration | A dedicated account and separate administrative identities can provide a boundary, but Object Lock alone does not create independent administration. | A dedicated tenant/subscription and separated administrative identities can provide a boundary, but immutability alone does not create independent administration. | No account/tenant or administrator is identified in project documentation. This is a blocker to selecting either destination. |
| Encryption | AWS documents default encryption for new S3 objects; customer-managed KMS keys are also available. TLS is supported, but policy must prevent insecure transport where required. | Azure Storage documents encryption at rest by default, optional customer-managed keys, and secure-transfer/TLS controls. | Provider defaults are not proof of the settings on an actual project account. Key custody, recovery, and configuration must be verified. |
| Audit evidence | CloudTrail can record relevant management/data events. Log-file integrity validation produces evidence that must later be explicitly validated; enabling it alone is not validation. Logs need a separately protected destination and retention. | Activity/resource logs can be exported and retained. Required data-plane coverage and persistence must be deliberately configured and checked; provider logging availability alone does not preserve the required audit trail. | No logging configuration, destination, custodian, or retention is verified for this project. |
| Backup and recovery | Object Lock protects retained versions but does not by itself prove an independently administered recovery copy or a tested restore. | Immutable Blob retention does not by itself prove an independent recovery copy or a tested restore. | The archive plan requires a separate backup boundary and restore test. Neither provider option satisfies this without additional design and evidence. |
| Retention consequences | Object Lock must be enabled with versioning; AWS documents that Object Lock cannot later be disabled or versioning suspended. Compliance retention cannot be shortened during its period; legal holds remain until removed. | Locked time-based retention cannot be shortened or removed, while its duration can be extended; legal holds remain until removed. | A mistaken duration or scope can make data inaccessible for deletion when desired. Do not enable a production lock before the owner settles retention and deletion policy. |

Provider feature comparison is based on official product documentation. It does not assess a particular account, contract, region, price, regulatory eligibility, or configuration.

## 5. Retention decisions required from the owner

Before any production retention lock is configured, the owner must decide:

- Retention duration separately for reviewer snapshots, adjudication records, inventories/manifests, audit logs, and recovery copies.
- The event from which each duration starts (for example, verified freeze or adjudication completion).
- Whether each object class uses a fixed time-based retention period, legal hold, or another approved mechanism.
- Which policy mode is required, including whether bypass is categorically prohibited.
- Treatment of corrections, superseded drafts, withdrawn participation, and newly created versions while prior versions remain locked.
- What may be deleted after expiry, who authorizes deletion, and what evidence records the deletion.
- Applicable institutional, contractual, privacy, and research-retention requirements, if any.

No duration, legal hold, deletion period, or retention mode is inferred or recommended as already approved. The existing archive plan marks backup frequency and recovery requirements as proposed pending owner approval.

## 6. Recommendation and next owner decision

**Recommendation: defer destination selection.** First ask the owner to identify whether an independently administered AWS account or Azure tenant/subscription is available for this project and identify its accountable administrator without sharing credentials. If neither can be confirmed, keep destination selection deferred and do not transfer data. If an eligible account is identified, assess its administrator separation, permitted data location, cost/contract, encryption and key recovery, audit export, independent backup, and retention controls before choosing a service or configuring an immutable policy.

The next owner decision is: **identify and authorize an independently administered archive account/tenant and its accountable administrator, or explicitly defer that decision until one is available.** The owner must separately approve the retention and deletion policy before any immutable retention lock can be configured.

## 7. Safety and implementation status

This was a documentation-only assessment. No accounts or cloud resources were created; no credentials or secrets were inspected; no data was uploaded or moved; no retention policy was configured; no Windows accounts or ACLs were changed; no candidate information was collected; and no annotation, v2 approval/freeze, or Phase 10 activity occurred.

## 8. Provider documentation

- [AWS S3 Object Lock overview](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)
- [AWS Object Lock management and configuration considerations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)
- [AWS S3 encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryption.html)
- [AWS S3 encryption in transit](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryptionInTransit.html)
- [AWS CloudTrail log-file integrity validation](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html)
- [Azure immutable Blob storage overview](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview)
- [Azure Storage security recommendations](https://learn.microsoft.com/en-us/azure/storage/blobs/security-recommendations)
- [Azure Storage security](https://learn.microsoft.com/en-us/azure/storage/common/secure-storage)
