# Phase 9.8 Dedicated v2 Workspace Security Design

**Project:** NeuroGraph-RAG  
**Prepared:** 2026-12-02  
**Status:** Proposed design only — not implemented or approved  
**Scope:** Future v2 reviewer workspaces on Windows/NTFS

## 1. Purpose and observed baseline

This design specifies a dedicated future-v2 workspace. It does not authorize account creation, ACL changes, data movement, annotation, or a v2 freeze.

The read-only readiness inspection found Windows 11 Home Single Language, a local NTFS D: volume, and no domain join. No local accounts matching `reviewer-a`, `reviewer-b`, `adjudicator-1`, `coordinator`, or `identity-custodian` were found. The D: root grants `Authenticated Users` Modify and `BUILTIN\Users` Read & Execute. These permissions flow into the project tree, including reviewer workspaces and `frozen`; there is no current reviewer isolation. The current process account belongs to local Administrators, while the inspected token is not elevated. Audit and backup configuration could not be confirmed because the session lacked required privileges. Full evidence is in `docs/research/phase_9_8_windows_access_readiness.md`.

**Implemented controls:** No dedicated v2 root, role accounts, protected role ACLs, audit policy, or backup configuration was verified. The local annotation CLI does not authenticate users, enforce filesystem access, freeze records, or provide paragraph-only saving.  
**Proposed controls:** All directory paths, account roles, ACLs, transitions, audit, and backup requirements below are recommendations awaiting owner decisions and an authorized implementation.

## 2. Proposed directory structure

Use a new dedicated root on the approved NTFS volume. The example path is a proposal, not an existing directory:

```text
D:\NeuroGraph-RAG\phase_9_8\v2-secure\
  inputs\approved-read-only\
  live\reviewer-a\
  live\reviewer-b\
  frozen\reviewer-a\
  frozen\reviewer-b\
  coordinator\blind-inputs\
  coordinator\crosswalk-and-reconciliation\
  adjudication\working\
  adjudication\frozen\
  identity\mapping\
  audit\
```

The new root must have inheritance reviewed and protected so broad permissions inherited from `D:\` do not apply. Do not use or alter existing `reviewer-a`, `reviewer-b`, `adjudicated`, or `frozen` historical directories as the v2 security boundary. Keep backups on a separate approved device or protected service, not under this root or on the same physical device as the only copy.

## 3. Separate accounts and role groups

Create five separate **individual, non-shared, standard Windows accounts**, one for each role:

- Reviewer A account, associated with pseudonym `reviewer-a`.
- Reviewer B account, associated with pseudonym `reviewer-b`.
- Adjudicator account, associated with pseudonym `adjudicator-1`.
- Coordinator account, associated with the coordinator pseudonym selected by the owner.
- Identity-custodian account, associated with the custodian identity selected by the owner.

These are role labels only. They do not identify or appoint people. The real persons, account names, role acceptance, and whether coordinator and identity custodian are distinct from each other remain owner decisions. Do not grant these accounts local administrator membership. Maintain the pseudonym-to-account/person mapping separately under the identity-custodian ACL.

Use separate local security groups for reviewer A, reviewer B, adjudicator, coordinator, identity custodian, security administrator, and backup operator, or another owner-approved equivalent. Grant permissions to these groups and verify their memberships. Do not use broad `Authenticated Users`, `Users`, shared-account, or repository-wide grants as role isolation.

## 4. Proposed NTFS access matrix

`None` means no access ACE should grant access to that role. `Modify` is limited to the role's designated working area. Administrators and SYSTEM remain privileged exceptions; their access should be minimized and audited where supported.

For the proposed ACLs, **Read** means NTFS Read & Execute (read/list/traverse without write); **Modify** means read, create, edit, and delete content within only the assigned working directory, but not change ACLs or ownership; **Full control** includes permission/ownership management and is restricted to SYSTEM and authorized security administrators. Do not grant reviewers `Write DAC`, `Change permissions`, or `Take ownership`. Backup operators are privileged because backup/restore rights may bypass ordinary file ACLs; their identity, scope, logging, and restore access require separate owner approval.

| Directory | Reviewer A | Reviewer B | Coordinator | Adjudicator | Identity custodian | Security admin / SYSTEM |
|---|---|---|---|---|---|---|
| `inputs\approved-read-only` | Read | Read | Modify/stage | Read approved instructions only | None | Full control |
| `live\reviewer-a` | Modify | None | None before freeze | None | None | Full control, emergency access logged |
| `live\reviewer-b` | None | Modify | None before freeze | None | None | Full control, emergency access logged |
| `frozen\reviewer-a` | Read own copy | None | Read after freeze | None until both frozen | None | Full control, archive administration logged |
| `frozen\reviewer-b` | None | Read own copy | Read after freeze | None until both frozen | None | Full control, archive administration logged |
| `coordinator\blind-inputs` | No cross-review access | No cross-review access | Modify/stage | None before freeze | None unless separately assigned | Full control |
| `coordinator\crosswalk-and-reconciliation` | None until released | None until released | Modify until sign-off; then read-only | Read only if needed for adjudication | None | Full control |
| `adjudication\working` | None | None | Read/stage after both freezes | Modify after both freezes | None | Full control |
| `adjudication\frozen` | Read only if owner releases final result | Read only if owner releases final result | Read | Read | None | Full control, archive administration logged |
| `identity\mapping` | None | None | None by default | None | Modify/read as assigned | Owner-designated, logged emergency access only |
| `audit` | None | None | None | None | None | Security administrator and approved auditor only |

This matrix is a proposal. In particular, coordinator access to blind inputs and to each live workspace must be settled by the owner. To preserve the strongest independence, give the coordinator no access to live annotation content before both submissions are frozen; a separate custodian can stage identical inputs if needed.

## 5. Reviewer isolation and inherited ACL handling

1. Place future-v2 work under the dedicated root, not in existing historical folders.
2. Protect the root ACL from inheritance and explicitly remove broad inherited `Authenticated Users: Modify`, general `Users: Read & Execute`, and any unrelated principal with access. Do not blindly remove SYSTEM or administrator access required for system operation and recovery.
3. Add only named role-group permissions required by the approved matrix. Give Reviewer A Modify only on A's live directory and Reviewer B Modify only on B's live directory. Do not grant either reviewer read/list/traverse rights to the other's live directory.
4. Check effective permissions, including group membership, inherited ACEs, owner rights, backup operators, and privileged administrators. Explicit deny ACEs are not a substitute for a correct allow-list; remove broad grants at the new root and verify effective access instead.
5. Test with harmless empty test directories while signed into each role account. Verify both positive access (own workspace) and negative access (other reviewer, adjudication before gate, identity map). Do not rely on ACL inspection alone as proof of effective isolation.

NTFS controls apply to Windows identities, not CLI pseudonyms. A shared Windows login makes reviewer separation impossible. A local administrator or SYSTEM can take ownership/change permissions and is a residual trusted role; NTFS alone cannot protect data from the host administrator.

## 6. Frozen snapshot protection

The CLI has no freeze/export operation. The proposed freeze is a controlled filesystem workflow:

1. Each reviewer declares their submission closed and stops editing their live directory.
2. A designated freeze operator copies the complete submission into that reviewer's `frozen` directory and creates the approved file inventory. The original live submission remains preserved.
3. A second authorized person verifies the copy and inventory against the declared submission before transfer. Record who froze and verified each copy, with timestamps and a manifest of included files.
4. Remove reviewer write access to the frozen directory; grant only read access according to the matrix. Retain SYSTEM/administrator recovery rights under audit. Do not let `Authenticated Users`, `Users`, or either reviewer group modify the archive.
5. Preserve a second protected backup copy under a separately approved access boundary. Any later correction becomes a new versioned artifact and inventory; never edit an existing frozen copy in place.

Read-only ACLs protect against ordinary users, not administrators. If stronger immutability is required, use an approved write-once/retention-locked archive or separate custodian-controlled medium. This capability has not been confirmed.

## 7. Adjudicator release gate

Keep the adjudicator out of both live reviewer directories and both frozen directories before the freeze gate. An access transition should occur only after:

- Reviewer A and Reviewer B each attest that their submission is complete and closed.
- Separate frozen copies and inventories have been created.
- The freeze operator and verifier attest that both copies match their declared submissions.
- The coordinator records the gate decision and time in the approved audit/reconciliation record.

Then grant the adjudicator read access to both frozen copies and Modify access only to the adjudication working directory. Do not grant access to the live directories. Keep reviewer access to the adjudication workspace withheld until the owner-approved release point. Revoke temporary access after the adjudication record is frozen if required by the approved policy.

Because no policy platform or automatic gate exists, an authorized administrator must carry out and log the permission transition. The local CLI cannot enforce this timing.

## 8. Audit, backup, and recovery requirements

**Audit:** With administrator privileges, configure and verify auditing for successful and failed reads, writes, deletions, renames, permission/ownership changes, and access transitions on live, frozen, adjudication, crosswalk, and identity directories. Restrict audit log access so reviewers cannot alter evidence. Specify a log custodian, monitoring cadence, retention, and response to unauthorized access. The current audit configuration is unverified; Event Log running is not sufficient evidence.

**Backup:** Select a separate protected device or approved service. Do not treat same-disk copies or shadow copies as the only backup. Keep backup access restricted to approved backup administrators, protect the pseudonym mapping separately, and define versioning and retention. No backup configuration was confirmed during inspection.

**Recovery:** Test restore using harmless test data before research work begins. Verify the restored folder's ACLs, owner, audit rules, and read-only frozen status, not only the file contents. Record recovery test date, operator, results, and corrective actions. Do not restore live or historical research files to a less-protected location.

## 9. Safe implementation and verification sequence

This sequence is a plan only; no step has been performed or authorized by this design.

1. Resolve owner decisions: identify people and role acceptance; appoint coordinator, identity custodian, administrator, and signatories; choose retention, access, auditing, backup, and freeze policy.
2. Confirm Windows Home is an approved host and that the required account, ACL, audit, and backup features can be configured and verified. If necessary controls cannot be supported, stop and select another approved storage option.
3. Have an authorized administrator prepare a new dedicated v2 root with protected inheritance and the approved least-privilege ACL. Leave existing project and historical annotation ACLs/data untouched.
4. Provision five distinct standard Windows accounts and role groups only after appointment and account-management approval. Keep administrator and backup-operator accounts separate from annotation roles.
5. Apply the approved directory matrix to the new root. Inspect ACLs and effective access at every child path; confirm broad groups and unresolved principals have no access.
6. Before any annotation data is placed there, sign in as each role and test the access matrix against empty test directories, including denied cross-reviewer access and denied adjudicator access before the freeze gate.
7. Configure and verify audit rules and protected log retention with benign test actions. Confirm each expected access and ACL change is logged.
8. Configure a separate protected backup and perform a harmless restore test. Verify restored ACLs and audit settings.
9. Review and sign off on the test evidence. Only then may the owner separately authorize prospective v2 annotation and later freeze steps. This design does not approve v2 or authorize Phase 10.

## 10. Controls implemented versus proposed

| Control | Status |
|---|---|
| Existing project Windows 11/NTFS baseline inspected read-only | Observed; evidence summarized in the Windows readiness report |
| Dedicated v2 root and directory structure | Proposed only; not created |
| Five individual role accounts/groups | Proposed only; none created or assigned |
| Reviewer-specific NTFS ACLs and adjudicator release gate | Proposed only; no ACLs changed |
| Audit policy/SACLs | Not verified; no changes made |
| Protected backup and restore procedure | Not verified; no changes made |
| Frozen v2 submissions/inventories | None created by this design; no freeze authorized |

## Remaining owner decisions

- Confirm actual human identities, role acceptance, account naming, and whether coordinator and identity custodian are separate people.
- Appoint the Windows administrator, coordinator, identity custodian, freeze operator, independent verifier, audit-log custodian, backup operator, and final signatories.
- Approve use of this Windows Home machine and the exact dedicated root location.
- Approve the ACL matrix, including coordinator's pre-freeze access and when reviewers may see adjudication results.
- Approve the identity-mapping custodian, access list, and protection method.
- Approve audit events, log access, monitoring, and retention.
- Select a separate protected backup target and approve backup access, recovery, retention, and deletion rules.
- Approve freeze/inventory procedure and sign-off gate, including adjudicator-access transition.
- Approve coordinator crosswalk/reconciliation format and sign-off for 391 paragraph IDs and 400 distinct question–paragraph pairs; identify final Phase 9.8 closure authority.
- Formal approval, effective date, and any v2 freeze remain separate decisions.

**Phase status:** Phase 9.8 remains open. V2 remains DRAFT and not frozen. Phase 10 remains blocked.
