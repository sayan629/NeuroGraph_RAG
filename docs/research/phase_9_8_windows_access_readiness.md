# Phase 9.8 Windows Account and NTFS Access-Control Readiness

**Project:** NeuroGraph-RAG  
**Inspection date:** 2026-12-02  
**Mode:** Read-only inspection  
**Decision:** Current configuration is not ready to enforce reviewer isolation

## Executive finding

The current permissions do **not** isolate reviewers, adjudicator, or frozen records. The D: root grants `Authenticated Users` Modify access, inherited throughout the project tree. The `reviewer-a`, `reviewer-b`, `adjudicated`, and `frozen` directories share the same broad inherited permissions. No role-specific access boundaries were observed.

No local Windows accounts named `reviewer-a`, `reviewer-b`, `adjudicator-1`, `coordinator`, or `identity-custodian` were found. The current process runs under a local account that is a member of the local Administrators group, but the current PowerShell token is not elevated. The account name and SID are omitted from this report.

Audit configuration could not be verified because the current session lacks the required security privilege. Backup tools are present, but configured backups and shadow copies could not be verified because elevated or Backup Operators privileges are unavailable. **Unknown does not mean disabled.**

NTFS could support the proposed model if an authorized administrator configures individual accounts and carefully protected ACLs. No such changes were made. The existing project tree is not suitable for blind reviewer work, delayed adjudicator access, identity-map protection, or immutable snapshots under the observed ACLs.

## Actual observed configuration

### Windows account and privilege

- Windows 11 Home Single Language, version 10.0.26200, build 26200.
- `D:` is a local fixed NTFS volume. The computer is not domain-joined.
- Current process: local-account session; current account belongs to local Administrators, but `WindowsPrincipal.IsInRole(Administrator)` returned `False` for this non-elevated process token. Account name and SID intentionally omitted; no credentials were accessed.
- Exact local-account lookups for the five role pseudonyms above returned no accounts. No role-to-other-account mapping was established.

### Observed NTFS ACLs

- At `D:\`, `Authenticated Users` has **Modify** and `BUILTIN\Users` has **Read & Execute**; `BUILTIN\Administrators` and `SYSTEM` have Full Control.
- `D:\NeuroGraph-RAG` inherits `Authenticated Users: Modify` and `BUILTIN\Users: Read & Execute`. It also has an explicit `CodexSandboxUsers: Modify` entry and an additional unresolved SID with Modify access. Administrator and SYSTEM Full Control entries are inherited. The unresolved SID is not reproduced here.
- The project root, annotation root, `reviewer-a`, `reviewer-b`, `adjudicated`, and `frozen` directories all have ACL inheritance enabled. Each inherits substantially the same permission set. No reviewer-specific allow/deny boundary was observed.
- The current `frozen` directory is writable by principals with inherited Modify access; its name does not make its contents immutable.

The inherited Modify permission means authenticated users covered by that ACE can potentially change or delete project files. General Users also have read access. These rights defeat reviewer confidentiality and frozen-snapshot integrity.

### Accounts, audit, and backup indicators

- The machine is not domain-joined and has no local accounts bearing the role pseudonyms. Other local accounts were not treated as role assignments without an owner-approved mapping.
- The Windows Event Log service is running; this alone does not prove object-access auditing is enabled.
- `auditpol` is available, but `auditpol /get /category:*` returned error `0x00000522` (required privilege not held). Reading directory audit rules with `Get-Acl -Audit` returned `PrivilegeNotHeldException`. Audit configuration is **unverified**.
- `VSS` and `wbengine` services exist but are stopped with Manual start type. `wbadmin` and `vssadmin` are available, but status/version and shadow-copy queries were denied for lack of elevated/backup privileges. Backup configuration is **unverified**; no configured backup or recoverable shadow copy was confirmed.

## Evidence and read-only commands

Commands were run from PowerShell. They queried configuration only. Failed queries did not alter settings.

```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber
whoami
[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Get-CimInstance Win32_ComputerSystem | Select-Object PartOfDomain
Get-LocalUser -Name reviewer-a, reviewer-b, adjudicator-1, coordinator, identity-custodian
Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'" | Select-Object DeviceID, DriveType, FileSystem
icacls D:\
icacls D:\NeuroGraph-RAG
icacls D:\NeuroGraph-RAG\data\benchmarks\musique\v1.0\annotations
icacls D:\NeuroGraph-RAG\data\benchmarks\musique\v1.0\annotations\reviewer-a
icacls D:\NeuroGraph-RAG\data\benchmarks\musique\v1.0\annotations\reviewer-b
icacls D:\NeuroGraph-RAG\data\benchmarks\musique\v1.0\annotations\adjudicated
icacls D:\NeuroGraph-RAG\data\benchmarks\musique\v1.0\annotations\frozen
auditpol /get /category:*
Get-Acl D:\NeuroGraph-RAG -Audit
Get-Service EventLog, VSS, wbengine
wbadmin get status
wbadmin get versions
vssadmin list shadows /for=D:
Get-CimInstance Win32_ShadowCopy
```

ACL results were summarized with personal account names and the unresolved SID redacted.

## Gaps against the proposed access model

| Requirement | Observation | Result |
|---|---|---|
| Reviewer A/B isolation | Both workspaces inherit broad Modify rights for Authenticated Users and identical additional principals. | **Fail** |
| Adjudicator access only after both freeze | Adjudicated workspace inherits the same access as reviewer workspaces; no staged permission transition exists. | **Fail** |
| Coordinator access restriction | No coordinator account or per-role ACL is configured. | **Not established** |
| Identity mapping protection | No identity custodian or separately restricted mapping location was verified. | **Not established** |
| Frozen snapshot protection | Frozen directory inherits broad Modify access. | **Fail** |
| Auditability | Event Log is running, but audit policy and directory SACLs could not be inspected. | **Unverified** |
| Backup/recovery | Backup tools exist, but configured backup versions and shadow copies could not be checked. | **Unverified** |
| Separate role accounts | No local accounts matching the role pseudonyms; no role mapping is documented. | **Fail / unassigned** |

### Specific risks

- **Administrators:** Administrators and SYSTEM have Full Control. A local administrator can take ownership or change ACLs; NTFS cannot protect files from the machine administrator.
- **Inherited permissions:** Broad rights originate at D: and flow into the project. Adding narrow child-folder permissions without removing or overriding broad inherited access would not isolate reviewers.
- **Shared accounts:** Permissions cannot distinguish two people using one Windows account. The current account has Modify access to the tree; role accounts are absent. Whether reviewers would share a login is not established.
- **Frozen files:** Broad inherited Modify permission allows authorized principals to edit or delete frozen artifacts and inventories.
- **Local backups:** A backup on the same physical device may be lost with that device and may share access risks. This inspection did not establish any separate protected backup.
- **Audit gaps:** Without verified access auditing and protected log retention, reads, edits, deletes, and permission changes may not be reconstructable.

## Recommended permission design

Use a **new dedicated future-v2 workspace root** with inheritance explicitly reviewed and protected. Do not change the current project root or historical reviewer, adjudicated, or frozen workspace ACLs as part of this assessment. An authorized administrator should provision individual non-shared accounts and role groups only after owner decisions.

| Location | Reviewer A | Reviewer B | Coordinator | Adjudicator | Identity custodian | Owner/admin |
|---|---:|---:|---:|---:|---:|---:|
| Common approved inputs | Read | Read | Prepare copies | No access unless needed | No access | Manage |
| Reviewer A live workspace | Modify own | No access | No pre-freeze access unless owner permits | No access | No access | Emergency/admin access, logged where available |
| Reviewer B live workspace | No access | Modify own | No pre-freeze access unless owner permits | No access | No access | Emergency/admin access, logged where available |
| Frozen reviewer copies | Read own | Read own | Reconcile after freeze | No access until both frozen | No access | Controlled archive administration |
| Adjudication workspace | No access until authorized | No access until authorized | Manage after both frozen | Work after both frozen | No access | Controlled administration |
| Identity mapping | No access | No access | No access unless separately authorized | No access | Restricted access | Owner oversight only as approved |

This is a recommendation, not an approved or configured ACL. If the coordinator must not see live judgments, a separate custodian should stage blind inputs and only transfer frozen materials to the coordinator. Keep identity mapping in a separate protected location with its own access list.

For the dedicated future-v2 root, remove broad `Authenticated Users: Modify` and general Users read access, retain necessary SYSTEM/administrator access, and grant least privilege only to named role accounts/groups. Verify effective access including inherited ACEs and group memberships. Restrict frozen archives to read-only access after freeze; maintain a separate backup under a distinct access and device boundary.

Configure and verify auditing for reads, writes, deletion, permission changes, and failed access on live workspaces, frozen archives, adjudication records, and identity mapping. Keep audit logs somewhere reviewers cannot alter. Select a separate protected backup target, define retention, and test restoration with harmless test files before relying on it.

## Step-by-step implementation plan (not performed or authorized)

1. **Owner decisions:** Confirm role acceptance and named people; appoint coordinator and identity custodian; approve platform, access matrix, audit and log access, retention/deletion, backup target, reconciliation sign-off, and closure authority.
2. **Provisioning authority:** Name the authorized administrator and confirm Windows Home on this machine is an approved host. Confirm a separate protected backup target exists. Do not use the current inherited project ACL for secure work.
3. **Accounts:** Only after authorization, provision individual standard accounts, not shared credentials. Store pseudonym mapping separately. No accounts were created in this inspection.
4. **New workspace root:** Prepare a dedicated v2 directory with inheritance reviewed and the approved role ACL. Leave historical reviewer workspaces, `adjudicated`, and `frozen` untouched.
5. **Isolation tests:** Before placing research annotations, use harmless empty test directories and each assigned login to confirm own-workspace access, cross-reviewer denial, adjudicator denial before freeze, and coordinator permissions at each stage. Record results.
6. **Freeze transition:** Document who attests both submissions are closed, makes frozen copies and inventories, sets archive read-only permissions, and grants adjudicator access after both are frozen. The CLI does not perform these controls.
7. **Audit:** Configure policy and directory audit rules with required privileges. Verify benign test accesses and ACL changes appear in protected logs.
8. **Backup:** Configure an approved separate target, retention, and access boundary; restore harmless test files to a test location and record the result.
9. **Reconciliation:** After both submissions are frozen, have the coordinator bind blind drafts through the approved crosswalk and reconcile 391 paragraph IDs and 400 distinct question–paragraph pairs separately. Obtain the approved sign-off.
10. **Readiness attestation:** Owner or designated security administrator reviews isolation tests, logs, archive protections, and backup recovery before prospective v2 annotation is separately authorized.

## Owner decisions still required

- Confirm named human identities, role acceptance, separate accounts, coordinator appointment, and identity custodian.
- Approve Windows local accounts on this Windows Home machine as the fallback and name the administrator responsible for provisioning and audit configuration.
- Approve the precise ACL matrix, including coordinator access before freeze and the procedure that enables adjudicator access after both submissions are frozen.
- Decide permitted access to the identity mapping and the identity custodian.
- Approve required audit events, log access, retention, and reviewer of audit evidence.
- Select a separate protected backup target; approve backup access, retention, deletion, and restoration-test responsibility.
- Approve snapshot/inventory process, reconciliation artifact format/location, sign-off procedure, and Phase 9.8 closure authority.
- Keep v2 formal approval, effective date, and any freeze decision separate. This readiness report authorizes none of them.

**Phase status:** Phase 9.8 remains open. V2 remains DRAFT and not frozen. Phase 10 remains blocked.

## Owner decision addendum — conditional Windows/NTFS fallback approval (2026-12-02)

The owner conditionally approved Windows 11 Home and NTFS as a fallback, subject to:

1. Independent archive protection.
2. Encryption verification.
3. Audit verification.
4. Backup and recovery verification.

This decision approves the platform as a possible fallback only. It does not alter the read-only configuration observations above and does not mean any control has been configured or passed. The current project ACLs remain unsuitable for reviewer isolation; the D: project tree must not be treated as a secure workspace. No accounts or ACLs may be created/changed under this approval alone.

Before an authorized implementation can be considered ready, select an external archive destination with an independent administrative boundary; verify the archive's immutable retention, encryption at rest and in transit, and separately preserved audit evidence; and complete a separate-backup restore test. All actions must be limited to newly authorized destinations and test data until the owner separately authorizes implementation. No research data may be moved or uploaded as part of this addendum.

The proposed control sequence and evidence requirements are detailed in [`phase_9_8_independent_archive_protection_plan.md`](phase_9_8_independent_archive_protection_plan.md). That plan is prospective only and does not configure or verify any control.

**Status:** Conditional platform approval recorded. Independent archive, encryption, audit, backup/recovery, people, access matrix, and implementation authorization remain pending. Candidate-information collection is not authorized. V2 remains DRAFT; Phase 9.8 is open; Phase 10 remains blocked.
