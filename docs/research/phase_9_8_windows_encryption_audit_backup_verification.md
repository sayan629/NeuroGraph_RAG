# Phase 9.8 Windows Encryption, Audit, and Backup Verification

**Project:** NeuroGraph-RAG  
**Inspection date:** 2026-12-03  
**Inspection mode:** Read-only, non-elevated PowerShell session  
**Overall result:** Required protection controls are not fully verified; several decisive checks require an elevated administrator session.

## Follow-up review status — 2026-12-03

No elevated administrator command outputs were included in the follow-up request, and no separate administrator-results artifact was located in the project documentation. Therefore, this update adds no new machine evidence. The classifications below remain based on the earlier non-elevated inspection; inaccessible checks remain **UNVERIFIED**, not failed or absent controls.

| Requested area | Current classification from available evidence | Follow-up result |
|---|---|---|
| Device Encryption eligibility/current state and D: encryption | **UNVERIFIED** | The prior `manage-bde`, BitLocker CIM, and TPM checks were denied or required elevation. No elevated output was available to resolve them. |
| Effective audit policy and project SACLs | **UNVERIFIED** | `auditpol` required a privilege not held by the session; reading the project SACL required `SeSecurityPrivilege`. No elevated output was available. |
| Security event-log configuration and retention | **VERIFIED (observed configuration only)** | The prior `wevtutil gl Security` output showed the channel enabled, `maxSize: 20971520`, `retention: false`, and `autoBackup: false`. No administrator output was available to supplement it. Independent log preservation remains **UNVERIFIED**. |
| Backup catalog and destination | **UNVERIFIED** | `wbadmin get versions` required elevation. No catalog or destination output was available. |
| Volume Shadow Copy inventory | **UNVERIFIED** | `vssadmin` required elevation and CIM enumeration failed. No elevated inventory was available. |

No requested control is reclassified as **NOT CONFIGURED** or **UNAVAILABLE** because the available evidence does not establish those conditions.

## 1. Scope and method

Inspection was limited to local Windows metadata, status commands, registry configuration keys, services, scheduled tasks, event-log configuration, and volume information. No recovery keys or credentials were requested or displayed. No backup or restore was triggered. No audit, encryption, account, ACL, or backup settings were changed.

Commands were run in PowerShell from `D:\NeuroGraph-RAG`. Output timestamps below use the workstation's reported local offset (`+05:30`). The shell reported that it was **not** running with an elevated administrator token.

## 2. Findings at a glance

| Control | Classification | Evidence and limitation |
|---|---|---|
| Windows 11 Home edition | **VERIFIED** | `Get-CimInstance Win32_OperatingSystem` returned `Microsoft Windows 11 Home Single Language`, version `10.0.26200`, build `26200`. |
| Device Encryption feature on this edition | **VERIFIED (edition-level only)** | Microsoft documents Device Encryption as available on a wider set of Windows editions including Home. Whether this particular hardware meets prerequisites and whether it is enabled remain **UNVERIFIED**. |
| Device Encryption availability on this device | **UNVERIFIED** | Machine-specific eligibility was not established. Microsoft directs an administrator to inspect “Automatic Device Encryption Support” in System Information. That elevated check was not performed. |
| D: encryption / BitLocker status | **UNVERIFIED** | `manage-bde -status D:` returned access denied; `Get-BitLockerVolume` could not query the volume in the non-elevated session. The cmdlet's “no associated BitLocker volume” message following its access-denied CIM error is not treated as proof of an unencrypted volume. |
| Audit policy | **UNVERIFIED** | `auditpol /get /category:*` failed because the required privilege was not held. |
| NTFS filesystem auditing capability | **VERIFIED (filesystem only)** | `Get-Volume` reports D: as NTFS. Windows supports file-system auditing through audit policy plus per-object SACLs; neither configured state could be verified in this session. |
| Audit policy and project SACLs | **UNVERIFIED** | `Get-Acl ... -Audit` failed because `SeSecurityPrivilege` was not present. |
| Security event-log channel | **VERIFIED (channel configuration)** | Security log is enabled, maximum size is 20,971,520 bytes (20 MiB), `retention: false`, and `autoBackup: false`. This does not establish independent or durable audit-log preservation. |
| Matching file-access audit events | **UNVERIFIED** | The query found no event ID 4663 results. No results are not proof that policy or SACLs are disabled. |
| Backup tools | **VERIFIED (tools present)** | `wbadmin.exe` and `vssadmin.exe` are present. Tool presence does not show that backups are configured. |
| Windows Server Backup catalog/configuration | **UNVERIFIED** | `wbadmin get versions` denied access and states it requires an elevated Administrator or Backup Operators session. |
| File History | **UNVERIFIED** | No File History PowerShell cmdlets were found; the service is stopped/manual, and queried registry keys exposed no destination or active backup configuration. A maintenance task exists. These observations do not conclusively prove that no other File History state exists. |
| Windows Backup app | **UNVERIFIED** | `Get-AppxPackage -Name Microsoft.WindowsBackup` returned no rows for the current user. No system-wide app or account-backup state was established. |
| Volume Shadow Copy state | **UNVERIFIED** | VSS and swprv services are stopped/manual. Shadow-copy and shadow-storage queries were denied; CIM shadow-copy enumeration failed initialization. No conclusion about existing snapshots or backup history is drawn. |
| Backup destination and successful recovery | **UNVERIFIED** | The volume listing showed fixed local volumes but did not establish any configured backup destination. No backup or restore was run. |

## 3. Exact commands and observed outputs

### 3.1 Session and operating system

**Timestamp:** `2026-12-03 01:00:01 +05:30`

Commands:

```powershell
Get-CimInstance Win32_OperatingSystem |
  Select-Object Caption,Version,BuildNumber,ProductType
[Security.Principal.WindowsPrincipal]::new(
  [Security.Principal.WindowsIdentity]::GetCurrent()
).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
```

Observed output:

```text
Caption     : Microsoft Windows 11 Home Single Language
Version     : 10.0.26200
BuildNumber : 26200
ProductType : 1
IsElevatedAdministrator=False
```

### 3.2 Encryption

Commands:

```powershell
Get-Command Get-BitLockerVolume, manage-bde, Get-Tpm
manage-bde -status D:
Get-BitLockerVolume -MountPoint D:
Get-Tpm
Get-CimInstance -Namespace root/CIMV2/Security/MicrosoftVolumeEncryption `
  -ClassName Win32_EncryptableVolume
```

Observed output summary, timestamp `2026-12-03 01:00:01 +05:30`:

- `Get-BitLockerVolume`, `manage-bde.exe`, and `Get-Tpm` were present.
- `manage-bde -status D:` returned: `ERROR: An attempt to access a required resource was denied. Check that you have administrative rights on the computer.`
- `Get-BitLockerVolume -MountPoint D:` returned `Get-CimInstance: Access denied` followed by `D: does not have an associated BitLocker volume.` Because the underlying query was denied, the latter line is not a reliable encryption-state result.
- `Get-Tpm` returned blank values for `TpmPresent`, `TpmReady`, `TpmEnabled`, and related fields in the initial call. A follow-up call reported `Administrator privilege is required to execute this command.`
- `Win32_EncryptableVolume` query returned `Access denied`.

Microsoft states Device Encryption is available on a wider range of editions including Home, while device eligibility depends on hardware and system prerequisites. Microsoft recommends checking “Automatic Device Encryption Support” in System Information run as administrator. The machine-specific eligibility and D: encryption state therefore remain **UNVERIFIED**. No recovery key was accessed. [Microsoft: Device Encryption in Windows](https://support.microsoft.com/en-us/windows/security/encryption/device-encryption-in-windows)

### 3.3 Audit policy, SACL access, and Security log

Commands:

```powershell
auditpol /get /category:*
wevtutil gl Security
Get-Volume | Select-Object DriveLetter,FileSystem,DriveType,HealthStatus
Get-Acl -LiteralPath 'D:\NeuroGraph-RAG' -Audit
Get-WinEvent -FilterHashtable @{LogName='Security';Id=4663} -MaxEvents 10
```

Observed output summary, timestamp `2026-12-03 01:00:01 +05:30`:

- `auditpol /get /category:*`: `Error 0x00000522 occurred: A required privilege is not held by the client.`
- `wevtutil gl Security`:

  ```text
  name: Security
  enabled: true
  type: Admin
  logFileName: %SystemRoot%\System32\Winevt\Logs\Security.evtx
  retention: false
  autoBackup: false
  maxSize: 20971520
  ```

- `Get-Volume` reported D: as `NTFS`, fixed, healthy, operational status `OK`.
- `Get-Acl ... -Audit`: `The process does not possess the 'SeSecurityPrivilege' privilege which is required for this operation.`
- Event query: `No events were found that match the specified selection criteria.`

Windows file access auditing requires both the appropriate Audit File System policy and matching object SACLs; the event query alone cannot verify either. Microsoft identifies event 4663 as an object access event generated when the SACL and requested access match. The channel is enabled, but its 20 MiB limit, `retention: false`, and `autoBackup: false` do not verify durable external audit preservation. [Microsoft: Audit File System](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/audit-file-system), [Microsoft: Event 4663](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-4663)

### 3.4 Backup mechanisms and Volume Shadow Copy

Commands:

```powershell
Get-Command Get-FileHistory, Get-WBPolicy, wbadmin, vssadmin
Get-ItemProperty 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\FileHistory'
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\FileHistory'
Get-ItemProperty 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\FileHistory'
Get-Service fhsvc
Get-ScheduledTask | Where-Object {
  $_.TaskPath -match 'FileHistory' -or $_.TaskName -match 'FileHistory'
}
Get-AppxPackage -Name Microsoft.WindowsBackup
Get-WindowsOptionalFeature -Online -FeatureName Windows-Backup
wbadmin get versions
Get-Volume
vssadmin list shadows
vssadmin list shadowstorage
Get-Service VSS,swprv
Get-CimInstance Win32_ShadowCopy
```

Observed outputs:

- At `2026-12-03 01:00:01 +05:30`, `wbadmin.exe` and `vssadmin.exe` were found; `Get-FileHistory` and `Get-WBPolicy` were not found as commands.
- At `2026-12-03 01:01:07 +05:30`, `HKLM:\SOFTWARE\Policies\Microsoft\Windows\FileHistory` was absent. `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\FileHistory` existed and exposed `MaxIdleBkpSizeDC=78643200`, `MaxPerdBkpSizeAC=104857600`, and `MaxPerdBkpSizeDC=52428800`; the current-user key showed a `RestoreUI` subkey, not a backup target. No destination path was returned.
- `fhsvc` was `Stopped`, `StartType: Manual`. A scheduled task `\Microsoft\Windows\FileHistory\File History (maintenance mode)` was `Ready`; task presence alone does not prove an active backup destination.
- `Get-AppxPackage -Name Microsoft.WindowsBackup` returned no rows for the current user.
- `Get-WindowsOptionalFeature ...` returned `The requested operation requires elevation.`
- `wbadmin get versions` returned access denied and stated the command must run in an elevated Administrator or Backup Operators session.
- `Get-Volume` listed fixed volumes: `D:` NTFS, 303,681,236,992 bytes; `C:` NTFS, 172,594,556,928 bytes; and three additional fixed FAT32/NTFS volumes without drive letters. No backup destination was identified by this query.
- `vssadmin list shadows` and `vssadmin list shadowstorage` each stated that elevated administrator privileges were required.
- `VSS` and `swprv` were both `Stopped`, `StartType: Manual`.
- `Get-CimInstance Win32_ShadowCopy` returned `Initialization failure`.

No backup or restore was triggered. No version/catalog result, external destination, or recovery success was verified.

## 4. Elevated checks still required

An authorized elevated administrator session is needed to complete these read-only checks:

1. Run System Information as administrator and record **Automatic Device Encryption Support**; do not expose recovery-key material.
2. Run `manage-bde -status` and `Get-BitLockerVolume` for D: and the OS volume; record only protection/encryption status, method, and percentage, never recovery keys or protectors containing secrets.
3. Run `Get-Tpm` to determine TPM presence/readiness if needed for Device Encryption eligibility.
4. Run `auditpol /get /category:*` and record the File System/Object Access subcategory settings.
5. Read the project directory's audit SACL with `Get-Acl -Audit`; record whether matching success/failure entries exist, without changing them.
6. Read current Security log configuration and inspect existing relevant events using `wevtutil`/Event Viewer. Record log size, retention/overwrite, auto-archive settings, and whether matching file-access events exist.
7. Run `wbadmin get versions` and inspect any configured backup policy/destination using available Windows tools. Do not initiate a backup.
8. Run `vssadmin list shadows` and `vssadmin list shadowstorage`; inspect `Win32_ShadowCopy` if supported. Do not create or delete snapshots.
9. Confirm any backup destination and whether it is separate from D:. Do not open or export unrelated data.

Windows documentation confirms that file auditing requires a matching SACL as well as the relevant audit policy, and recommends limiting audit scope to avoid excessive event volume. [Microsoft: Audit File System](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/audit-file-system)

## 5. Conclusion and next action

The Security event-log channel configuration and the local NTFS volume type were observable, but encryption state, effective audit policy/SACLs, backup catalog, shadow-copy inventory, and recovery capability were not established because the session lacked required privileges or the relevant interfaces returned no verified state. These checks are **UNVERIFIED**, not failed controls. No durable, independently administered backup or audit archive is verified.

**Exact next action:** have an authorized administrator run the read-only elevated checks in Section 4 and append their timestamped outputs to the evidence record. Do not enable or change settings during that verification. Any configuration work requires separate approval and is outside this inspection.

## 6. Safety confirmation

No audit policies, encryption settings, accounts, ACLs, or backup settings were changed. No backup or restore was triggered. No research data was moved or uploaded; no candidate information was collected; no Phase 10 work occurred. Historical records and unrelated working-tree changes were not modified.
