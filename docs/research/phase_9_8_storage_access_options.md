# Phase 9.8 Storage and Access-Control Options

**Project:** NeuroGraph-RAG  
**Prepared:** 2026-12-02  
**Status:** Read-only options assessment; no platform, account, permission, or service is assumed configured

## Purpose and existing workflow constraints

This report compares storage designs for prospective Phase 9.8 human annotation. It does not configure a system, create accounts, inspect or disclose personal identities, or authorize annotation or a v2 freeze.

The current workflow uses local filesystem workspaces. The CLI records a `reviewer_id`, guideline version, and role, but does not authenticate users or enforce filesystem permissions. Separate directories organize work but are not security boundaries by themselves. The CLI has no freeze/export operation; submissions must be frozen separately before they are shared or merged into a new adjudication workspace. Merge does not freeze inputs. The CLI also does not provide a complete append-only revision log. Blind paragraph drafts require coordinator handling outside the question-bound save workflow. See `docs/research/phase_9_8_reviewer_governance_proposal.md` and `docs/research/phase_9_7_implementation.md`.

Every option must support these governance rules: Reviewer A and Reviewer B cannot access each other's live submissions; the adjudicator receives access only after both submissions are frozen; coordinator access is limited to approved duties; the identity mapping is separate from annotation records; and original submissions, revisions, frozen snapshots, inventories, crosswalks, and adjudication history are preserved. No option below is known to be available or configured for this project.

## Option 1 — Separate Windows accounts with NTFS directory permissions

**Fit:** Closest to the existing D-drive and PowerShell workflow, if separate Windows accounts and administrator support are available.

| Requirement | Assessment |
|---|---|
| Reviewer isolation | Can isolate each live workspace by assigning its directory to the corresponding Windows account and a limited custodian group, removing access for the other reviewer and adjudicator. Parent-folder inheritance and effective permissions must be checked. A machine administrator may still be able to access the files. |
| Adjudicator access after freeze | Keep the adjudicator out of both live directories. After both snapshots are frozen, grant access to copies in a separate adjudication directory or change permissions under a logged procedure. The coordinator may need access earlier to manage inputs; that access should be explicit. |
| Coordinator access | Grant only the coordinator and designated custodian access needed to prepare blind copies and reconcile coverage. If the coordinator must remain unable to inspect live judgments, use a trusted custodian for staging or separate the coordinator's pre-freeze and post-freeze duties. |
| Audit logging | NTFS access auditing can be configured through Windows audit policy and directory auditing, but it is not supplied by the annotation CLI and is not guaranteed to be enabled. Validate that events are recorded and retained before relying on them. |
| Snapshot and revision preservation | Copy each submission into a separate archive location before sharing; restrict write access to the archive and preserve its inventory. The CLI's ledger edits are not a complete event log, so keep milestone copies and explicit revision-to-record mappings. Backups are needed for device failure. |
| Identity mapping protection | Store the pseudonym-to-person mapping in a separate directory with more restrictive permissions than the annotation workspaces. Limit access to an owner-designated identity custodian and any explicitly authorized administrator. |
| Complexity and limitations | Moderate operational effort: create and manage accounts, inspect inherited/effective ACLs, administer access transitions, configure audit policy, and maintain backups. Isolation depends on correct host administration and does not protect against administrators or other users with elevated access. No such accounts or ACLs are assumed to exist. |

## Option 2 — Restricted institutional cloud storage, if available

**Fit:** Potentially strongest governance option if an institution provides a managed service with individual accounts and verifiable access controls. Availability and suitability are unknown.

| Requirement | Assessment |
|---|---|
| Reviewer isolation | Use separate private reviewer areas with individually assigned accounts; verify that each reviewer cannot list, search, preview, or restore the other's files. Shared links and inherited group memberships must be reviewed. |
| Adjudicator access after freeze | Keep the adjudicator excluded from live reviewer areas. After both submissions are frozen, give access to frozen copies or a separate adjudication area. Confirm that administrators or workflow settings do not expose drafts early. |
| Coordinator access | Assign the coordinator only the access needed for blind materials and coverage reconciliation. Decide whether the coordinator can access live annotation content before freeze; if not, stage inputs through a separate custodian. |
| Audit logging | A managed service may provide account, sharing, and file-access logs. Confirm the event types, who can read logs, retention period, export capability, and whether administrator access is logged. Do not assume these capabilities without checking the selected service and configuration. |
| Snapshot and revision preservation | Prefer version history, retention controls, and a separately permissioned frozen archive. Export each frozen submission and its inventory to a durable project-controlled archive; cloud version history alone may not satisfy the project's immutable snapshot requirements. |
| Identity mapping protection | Keep the identity key in a separate, restricted location or approved identity-management service. Restrict access to the designated custodian; do not place real names in annotation workspaces or shared reviewer folders. |
| Complexity and limitations | Low-to-moderate reviewer setup if already institutionally supported, but requires service approval, account provisioning, access review, data-governance confirmation, and an export/retention plan. Availability, institutional policy, administrator visibility, audit features, and long-term access are all unverified. |

## Option 3 — Controlled shared repository with separate private reviewer workspaces

**Fit:** Can preserve text history and support review after freeze, but only if the hosting system supports genuinely separate private access boundaries. A single shared repository with reviewer-specific branches is not reviewer isolation.

| Requirement | Assessment |
|---|---|
| Reviewer isolation | Separate branches in one repository generally do not hide content from users who can read the repository. Isolation requires separate private repositories or separately permissioned projects, accounts, and access lists. Confirm that forks, pull requests, CI logs, caches, and repository administrators cannot reveal drafts. |
| Adjudicator access after freeze | Keep the adjudicator out of both private reviewer repositories until each submission is frozen and transferred to a separate adjudication repository. Shared repository membership would defeat this boundary. |
| Coordinator access | The coordinator may need permission on both reviewer spaces for staging and reconciliation, which creates broad pre-freeze access. If that access is not acceptable, use a custodian to prepare inputs and grant the coordinator access only to the frozen exports and manifests. |
| Audit logging | Hosting-platform audit logs may record access and changes, but availability and retention depend on the service and account plan. Git commit history is not an access log, and it can be rewritten by users with repository permissions. |
| Snapshot and revision preservation | Git commits retain versions when protected, but branches and commits are not immutable by default. Protect frozen tags/archives, deny force-push or deletion where supported, and export frozen copies plus inventories outside the active repositories. Existing local working-tree changes make accidental staging or publishing an additional concern. |
| Identity mapping protection | Keep the mapping outside repositories. Never rely on private branches in a shared repository to conceal the mapping from other repository members. Use a distinct restricted store and access list. |
| Complexity and limitations | High setup and review burden: private repository provisioning, membership audits, branch/PR/CI leak checks, protected history, export, and credential management. No remote host, private repositories, or access settings are assumed to be configured. |

## Recommendation

**Safest if available and verified:** an institution-managed restricted storage service that supports individual accounts, separate reviewer workspaces, staged adjudicator access, auditable access logs, retention/version controls, and exportable frozen archives. It is the strongest option of the three only if those controls are confirmed in the actual service and institutional policy.

**Most practical local fallback for the existing architecture:** separate Windows user accounts with NTFS permissions on distinct workspace directories, plus a separately restricted identity-mapping location, configured audit logging, milestone backups, and read-only frozen archive copies. This fits the current D-drive/PowerShell workflow and the CLI's directory-based workspace model. It is not safe to treat ordinary separate folders under one account as isolation, and an administrator can still access local files.

Do not use a single shared repository with branches as the live reviewer-isolation mechanism. A shared repository may be considered for frozen, non-sensitive materials or final releases after owner approval and access review; private repositories would need to be genuinely separate and independently permissioned.

No choice is implemented or approved by this report. Before any prospective v2 annotation begins, the owner should select the platform, confirm effective access boundaries and audit evidence, assign the identity custodian, and approve preservation and retention rules. Do not move historical submissions or frozen snapshots as part of this assessment.

## Remaining owner decisions

- Is an institution-managed restricted service available and approved for these research records? If so, identify the service owner and service/workspace.
- If not, who will provision and administer separate Windows accounts, NTFS ACLs, audit policy, backups, and protected archive directories on the approved machine?
- Which users or roles may access each live reviewer workspace, coordinator staging area, frozen archive, adjudication workspace, and identity-mapping store?
- Can the coordinator access live submissions before both are frozen, or must a separate custodian stage inputs and provide only post-freeze materials?
- Who can access platform audit logs, what events must be retained, and for how long?
- Where will the pseudonym-to-person mapping reside, who is its custodian, and what is its access policy?
- What retention and deletion rules apply to drafts, revisions, frozen snapshots, inventories, crosswalks, adjudication history, backups, audit logs, and identity mappings?
- Who performs and independently verifies the freeze, inventories, access transition to adjudication, and final 391-ID/400-pair reconciliation sign-off?

**Phase status:** This options assessment does not close Phase 9.8, approve or freeze v2, authorize annotation, or unblock Phase 10.
