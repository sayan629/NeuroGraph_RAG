# Phase 9.8 Windows Security Implementation Preflight

**Project:** NeuroGraph-RAG  
**Prepared:** 2026-12-03  
**Mode:** Read-only preflight  
**Recommendation:** **NO-GO for implementation or candidate-information collection at this time.** Local accounts and NTFS DACLs are technically feasible, but current inherited ACLs, unverified audit/backup/encryption, and unresolved owner decisions prevent readiness.

This report does not create accounts, change ACLs, move files, or authorize candidate-information collection. It does not formally approve or freeze v2 or authorize Phase 10.

## 1. Inputs and scope note

Read the available:

- `docs/research/phase_9_8_windows_access_readiness.md`
- `docs/research/phase_9_8_v2_workspace_security_design.md`
- `docs/research/phase_9_8_execution_tracker.md`

The requested `docs/research/phase_9_8_windows_security_implementation_checklist.md` **does not exist at that path** in this checkout, and no matching Windows/security checklist was found under `docs/research`. Its requirements could not be inspected. This report uses the implementation sequence and verification criteria in the workspace security design and readiness report; the missing checklist should be restored or its intended path corrected before implementation.

## 2. Verified facts

### Operating system and privilege

- Read-only CIM inspection reports **Microsoft Windows 11 Home Single Language**, version `10.0.26200`, build `26200`. Microsoft maps build 26200 to Windows 11 version 25H2 in its [Windows 11 release information](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information).
- `Get-ComputerInfo` in this session also returned a legacy product label of “Windows 10 Home Single Language” and version `2009`. This conflicts with the CIM caption; rely on Windows Settings > System > About and the current OS build for implementation records, and resolve the metadata discrepancy during preflight.
- The current process is a non-elevated administrator token; the privilege test returned `False`. No account name or credential is included here.
- Read-only lookup found no local accounts named for `reviewer-a`, `reviewer-b`, `adjudicator-1`, `coordinator`, or `identity-custodian`.

### Filesystem, permissions, and tools

- The prior read-only readiness report records `D:` as a local fixed NTFS volume. A current non-elevated `fsutil` volume query was denied, so this preflight did not independently re-confirm the volume format.
- A current read-only ACL query on `D:\NeuroGraph-RAG` still shows inherited `Authenticated Users: Modify` and `BUILTIN\Users: Read & Execute`, plus an explicit sandbox-group Modify entry and an unresolved SID with Modify access. These broad grants must not flow into a future restricted root.
- `icacls.exe`, `auditpol.exe`, and `net.exe` are present. Read-only `Get-LocalUser`/`Get-LocalGroup` inspection commands are available, but `New-LocalUser`, `New-LocalGroup`, and `Add-LocalGroupMember` were **not returned** by the current shell's `Get-Command` check. Do not assume those provisioning cmdlets are available in this shell; Microsoft documents adding local accounts through Settings, and the approved provisioning path must be confirmed before use. No account was created.
- `secpol.msc` is absent. Do not plan on the Local Security Policy graphical console for this Home installation; `auditpol.exe` offers a command-line path to test, subject to privileges and successful verification.
- `auditpol /get /category:*` returned `0x00000522` (“A required privilege is not held by the client”). The current session could not inspect audit policy/SACLs. The prior readiness report also found `Get-Acl -Audit` privilege failure.
- `manage-bde -status D:` and `fsutil` volume inspection were denied in the current non-elevated session. Encryption status is **unverified**. The prior report says backup tools are present, but configured backups, shadow copies, and restore capability were not verified.

### Prior project inspection

`phase_9_8_windows_access_readiness.md` reports the same broad inherited D: permissions, no role-specific ACLs, and no staged adjudicator gate. It records Event Log running but correctly treats audit configuration and backup as **unverified**. No security changes were made.

## 3. Windows Home capability assessment

| Requirement | Assessment |
|---|---|
| Separate local sign-in accounts | **Technically feasible.** Microsoft documents adding local accounts through Windows account settings. Separate accounts are necessary for identity-level ACL separation; a shared login cannot distinguish reviewers. [Microsoft guidance](https://support.microsoft.com/en-us/windows/security/identity-signin/manage-user-accounts-in-windows) |
| Five-role model | **Technically feasible in principle** as five distinct standard local accounts for Reviewer A, Reviewer B, adjudicator, coordinator, and identity custodian. Current role accounts are absent. The recruitment contact must be a different person from the identity custodian; whether that contact is also the coordinator is undecided and could affect the number of people/accounts. Microsoft documents adding local accounts through Settings; the current shell did not expose `New-LocalUser`/`New-LocalGroup` provisioning cmdlets. |
| NTFS discretionary permissions | **Technically feasible in principle.** `icacls` supports explicit grants and inheritance control. This does not prove a proposed ACL works; effective-access tests are mandatory. [Microsoft `icacls` documentation](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/icacls) |
| Non-elevated administrator session | **Insufficient.** UAC runs ordinary processes with a standard token even for an administrator account; privileged operations require elevation. [How UAC works](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/user-account-control/how-it-works) |
| Audit policies and SACLs | **Possible but not certified on this machine.** `auditpol.exe` is present and documented for Windows 11; setting system audit policy requires write/full-control to its security descriptor or `SeSecurityPrivilege`. File-system events require an enabled audit subcategory and a matching SACL. The current query failed for insufficient privilege; `secpol.msc` is absent. Test the command-line route in an elevated authorized session. [Microsoft `auditpol set`](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/auditpol-set), [Audit File System](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/audit-file-system) |
| Encryption at rest | **Conditional limitation.** Windows Home does not include BitLocker Drive Encryption or built-in EFS file/folder encryption. Device Encryption may be available on compatible Home hardware; it is not automatically enabled for a local-account setup. D: encryption could not be checked. Do not assume encryption. [Device Encryption](https://support.microsoft.com/en-us/windows/security/encryption/device-encryption-in-windows), [BitLocker availability](https://support.microsoft.com/en-us/windows/security/encryption/bitlocker-drive-encryption), [EFS Home limitation](https://support.microsoft.com/en-us/windows/security/encryption/how-to-encrypt-a-file-or-folder) |
| Separate backup and restore | **Technically possible only with an approved target and verified procedure; currently unverified.** A second directory on D: is not a separate device boundary. Restore must preserve intended ACLs and encryption. |
| Frozen-snapshot protection | **Read-only protection against ordinary roles is feasible; absolute immutability against local administrators is not.** Administrators/SYSTEM can take ownership or change ACLs. Local NTFS snapshots and logs cannot be represented as tamper-proof against a privileged administrator. If that assurance is required, use separately approved write-once/retention-locked storage or another controlled platform; none is confirmed. |

## 4. Avoiding inherited broad permissions

For a **new dedicated root only**, an authorized administrator can disable inheritance there and replace inherited entries with a reviewed explicit allowlist. Merely adding narrow reviewer grants to a child does not cancel inherited `Authenticated Users: Modify` or `Users: Read & Execute` rights. The root must retain necessary SYSTEM/admin recovery access, grant each role only approved paths, and exclude broad groups and unresolved SIDs.

Do not change `D:\`, `D:\NeuroGraph-RAG`, historical reviewer directories, `adjudicated`, or `frozen`. Inspect parent and child ACLs and group memberships before and after changes. Export the new root's initial ACL and keep an independent recovery copy before applying an allowlist. Do not roll back by resetting inheritance if that reintroduces broad grants.

## 5. Required administrator privileges

Use a named, owner-authorized administrator in an **elevated** session for approved provisioning. The current non-elevated token is insufficient. Administrative operations include:

1. Creating local accounts/groups, setting account types, and changing group memberships.
2. Creating the dedicated root and modifying its owner/DACL/inheritance; changes require appropriate ownership or `WRITE_DAC` rights.
3. Setting system audit policy. Microsoft specifies `SeSecurityPrivilege` (Manage auditing and security log) or write/full-control to the policy object for `auditpol` set operations; setting SACLs requires the appropriate security privilege.
4. Reading/configuring protected audit settings and verifying disk-encryption status/recovery handling.
5. Inspecting backup status and configuring/restoring a protected backup where the selected utility requires administrative or backup-operator rights.

Keep the administrator account separate from reviewer accounts. Do not perform annotation work under an administrator login.

## 6. Safe implementation sequence (proposed only)

1. **Resolve owner prerequisites.** Approve Windows Home as a candidate host or choose another platform; name/authorize an administrator; decide candidate and reviewer account/person mappings; confirm the recruitment-contact/identity-custodian separation; approve root paths, ACL matrix, audit requirements, encryption requirement, backup boundary, retention, verifier, and residual administrator risk.
2. **Resolve the checklist gap.** Restore or identify the intended security checklist. Confirm Windows edition/build in Settings and verify D: format, Device Encryption support/status, audit privilege, and backup target using an elevated authorized account. Do not change settings during inspection.
3. **Prepare an empty test root only after separate implementation authorization.** Select a dedicated location outside historical research folders. Record parent ACLs and owners. Do not place candidate or annotation data there.
4. **Provision distinct standard accounts.** Create separate role accounts, use an approved credential method, test sign-in, and confirm they are not local administrators. Recruitment contact and identity custodian must be different people; whether the contact is also coordinator remains an owner decision.
5. **Apply least-privilege ACLs to the new root.** Disable inherited broad grants on that root, replace them with explicit required entries, retain SYSTEM/admin recovery, and create approved subdirectories for candidate register, identity mapping, each live reviewer workspace, snapshots, audit output, and adjudication. Do not edit ACLs elsewhere.
6. **Test effective access with harmless dummy files.** Sign in as each role separately. Check permitted and denied access, inherited entries, ownership, group membership, and ACL-change rights. Test reviewer A/B isolation and adjudicator denial before both verified freezes; test any authorized transition only on dummy data.
7. **Configure and verify audit.** In an elevated authorized session, configure the required policy and SACLs. Generate harmless successful and failed read/write/delete and ACL-change events; verify the event content and that reviewed roles cannot alter the logs. If Home cannot configure or retain required events, stop and select another platform.
8. **Verify encryption.** Inspect Device Encryption support and status using Windows settings/system information and an elevated status query. If required encryption is unavailable for this hardware/edition or D:, do not store candidate identities there; choose a separately approved encrypted service/device. Confirm recovery-key custody without storing keys beside the data.
9. **Verify protected backup and restore.** Use an approved separate device/service; restore dummy files to a test location and verify ACLs, encryption, audit coverage, and deletion handling. Same-volume copies or unverified shadow copies are insufficient.
10. **Test snapshots.** Verify ordinary role accounts cannot write/delete/rename frozen copies or inventories. Document that a privileged administrator can override local ACLs; use external write-once/retention-locked storage if administrator-resistant immutability is required.
11. **Independent acceptance.** A separate verifier signs the test evidence. The owner reviews it and gives separate written authorization before candidate-information collection. Until then, do not solicit or receive candidate data.

## 7. Rollback and recovery

This is a future procedure, not an action taken now:

- Stop before introducing real data if account, ACL, audit, encryption, or backup tests fail.
- Quarantine the new test root; do not change the existing project or historical ACLs.
- Use the saved baseline ACL and verified recovery account to restore the prior ACL **only on the new root**. Do not reset to parent inheritance if that would restore broad grants. Re-test effective access.
- If role accounts were provisioned, disable sign-in or remove their new-root access under owner authorization. Do not delete accounts until file ownership, logs, and recovery materials are understood.
- Preserve harmless test evidence and record failure/remediation. If real candidate data were accidentally introduced, stop access, notify the owner/security contact, preserve evidence, and use the separately approved incident/deletion procedure.
- If ACL recovery cannot be verified, keep the root inaccessible to ordinary users and do not use the machine for candidate information; select another approved platform.

## 8. Exact tests required before candidate-information collection

Use dummy records only. Save each result with account/role reference, time, and independent verifier sign-off.

1. **Account separation:** five distinct standard role accounts exist; SIDs and groups are documented in a restricted security record; no shared login; recruitment contact and identity custodian are different people. Resolve whether the contact is the coordinator or requires an additional account.
2. **ACL inspection:** a full path walk shows no inherited `Authenticated Users: Modify`, broad `Users` access, or unresolved SID in the dedicated root; only reviewed principals appear; SYSTEM/admin recovery is limited and documented.
3. **Positive/negative access matrix:** each role can perform only approved tasks. Reviewer A cannot read/write B's live directory and vice versa. Adjudicator cannot access live or frozen submissions before both freezes. Identity mapping is accessible only to approved custodian/recovery principals; recruiter has only approved intake access.
4. **Privilege boundaries:** reviewer/coordinator/custodian accounts cannot change DACLs, ownership, account/group membership, or audit policy. Admin setup works only through elevated authorization. Record exceptions.
5. **Audit completeness:** successful/denied access, create/write/delete/rename, ACL/owner change, and staged adjudicator release produce the expected audit evidence; logs are protected; audit policy/SACLs survive restart and test restore. Current status is unverified.
6. **Encryption:** confirm support and enabled state for the actual data volume; validate recovery key separation. If Home Device Encryption is unavailable and encryption is required, collection fails preflight. EFS is unavailable on Home.
7. **Backup/restore:** restore dummy candidate register and identity-map files from a separate protected target; verify content, ACLs, encrypted state, auditing, and deletion/retention behavior.
8. **Frozen-copy controls:** ordinary roles cannot alter snapshots/inventories; access transitions are logged. Document admin override; if the accepted requirement disallows admin override, verify an external write-once/retention-locked repository.
9. **Withdrawal/deletion rehearsal:** exercise dummy opt-in, correction, withdrawal, deletion in active stores and approved backup propagation. The final schedule and consent process must first be owner-approved.
10. **Independent sign-off:** a separate verifier checks all results and the owner authorizes collection. Any failed, unavailable, or unreviewed control means **NO-GO**.

## 9. Requirements not met or not yet proven

- **Current isolation:** fails in the existing D:/project tree because of inherited broad access. A new root could avoid it, but has not been created or tested.
- **Administrator-resistant snapshots/audit:** cannot be guaranteed by local NTFS on this host. An external protected archive/log boundary is required if the threat model includes privileged administrators.
- **Built-in per-file/folder encryption:** EFS is unavailable in Windows Home. Whole-device Device Encryption is conditional and unverified. If per-folder encryption is mandatory, this Home installation cannot meet it with built-in EFS.
- **Audit on this exact Home installation:** unresolved. `auditpol.exe` exists, but the current query failed for insufficient privilege and the Local Security Policy GUI is absent. An elevated test must prove policy/SACL configuration and protected log retention; otherwise use another platform.
- **Backup/restore:** not verified. Available tools do not establish a separate configured backup or successful recovery.
- **Owner/operational approvals:** no administrator, recruitment contact, identity custodian, verifier, location, ACL matrix, retention schedule, or consent/withdrawal procedure is approved/configured.
- **Requested checklist:** not found at the specified path.

## 10. Next owner decision

**Next decision required:** decide whether to accept Windows 11 Home/NTFS as a conditional fallback with (a) standard-user isolation only, (b) administrator override and local-log tampering as residual risks, (c) no built-in EFS per-folder encryption, and (d) an external protected archive/backup requirement for stronger assurance—or select another platform. This decision is required before implementation authorization. It does not authorize candidate-information collection.

## Sources and project records

Project records inspected:

- `docs/research/phase_9_8_windows_access_readiness.md`
- `docs/research/phase_9_8_v2_workspace_security_design.md`
- `docs/research/phase_9_8_execution_tracker.md`
- Requested but unavailable: `docs/research/phase_9_8_windows_security_implementation_checklist.md`

Microsoft documentation:

- [Manage user accounts in Windows](https://support.microsoft.com/en-us/windows/security/identity-signin/manage-user-accounts-in-windows)
- [`icacls` command](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/icacls)
- [`auditpol set`](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/auditpol-set)
- [Audit File System](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/audit-file-system)
- [How User Account Control works](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/user-account-control/how-it-works)
- [Device Encryption in Windows](https://support.microsoft.com/en-us/windows/security/encryption/device-encryption-in-windows)
- [BitLocker edition availability](https://support.microsoft.com/en-us/windows/security/encryption/bitlocker-drive-encryption)
- [Encrypting a file or folder (EFS)](https://support.microsoft.com/en-us/windows/security/encryption/how-to-encrypt-a-file-or-folder)
- [Windows 11 release information](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information)
