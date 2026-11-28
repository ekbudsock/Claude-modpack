# Handoff: Intel → AM4 Migration Tool

> **For the Claude Code instance reading this:** you are running on the user's Windows 11 PC, the one being upgraded. A planning session in the cloud produced this document; no code exists yet. Your job is to build the tool described below, on this machine, and help the user through the migration. Read the whole file before doing anything.

---

## 1. User preferences (follow these strictly)

- **Ask clarifying questions** before any multi-step task if critical context is missing.
- **Show a short plan and get approval** before complex, multi-step work.
- **Ask for confirmation before deleting, editing or overwriting** any file, code or document.

---

## 2. The migration

| | Current | Target |
|---|---|---|
| CPU | Intel Core i5, 9th gen ("Coffee Lake Refresh") | AMD Ryzen 7 5800X |
| Motherboard | Intel 300-series chipset board (ask the user for the exact model) | **ASUS TUF Gaming B550-PRO** (DDR4) |
| OS | Windows 11, **keeping the current install** (no clean reinstall) | same install, moved to the new hardware |

Unknowns. Confirm these with the user, or detect them automatically:
- Exact Intel CPU and motherboard models.
- Whether they're reusing their RAM, GPU, cooler and drives.
- **GPU:** the Ryzen 7 5800X has **no integrated graphics**. If the user currently relies on the Intel iGPU, they **must** have a dedicated GPU before the swap. Check this early and flag it loudly.
- Whether the user's cooler has an AM4 mounting kit.

---

## 3. What to build

### 3a. Main deliverable: a Windows GUI program
- **PowerShell 5.1 + WPF** (built into Windows 11, needs no extra runtime), in one `.ps1` file.
- Compile it to an `.exe` with **ps2exe**:
  `Install-Module ps2exe -Scope CurrentUser`
  `Invoke-ps2exe .\AM4Migration.ps1 .\AM4Migration.exe -requireAdmin -noConsole -title "AM4 Migration Assistant"`
- Also ship a fallback launcher, `Run-AM4Migration.bat`. It starts the `.ps1` elevated with `-ExecutionPolicy Bypass`, because Defender sometimes flags ps2exe executables.
- **Default location** (confirm with the user): `%USERPROFILE%\Desktop\AM4-Migration\`

**User interface:**
- Three tabs or sections: **Phase 1: Before swap**, **Phase 2: Hardware swap** and **Phase 3: After swap**.
- Each checklist item shows:
  - a status light: ⚪ not checked / 🟢 OK / 🟡 needs attention / 🔴 problem,
  - a short description,
  - an **Action** button where the tool can do the step,
  - an **Info** button that explains *why* the step matters, in plain language,
  - a manual "Done" tick box.
- Progress is saved to `state.json` next to the program and reloaded at startup, so it survives reboots and the hardware swap.
- A log pane, plus a `logs\` folder with timestamped logs of every action.
- On launch, run all *read-only* checks automatically to fill in the status lights.

**Safety rules (non-negotiable):**
- Read-only checks run freely. **Every action that changes something needs a Yes/No confirmation** that states exactly what will happen.
- **Never delete or move user files.** Never uninstall software silently: open the uninstall page and let the user do it.
- Never use `robocopy /MIR`, `/MOV` or `/PURGE`.
- Write recovery keys and backups to locations the **user chooses**, and recommend a USB drive or another off-PC location.

### 3b. Secondary deliverable: a phone-friendly checklist
- The PC will be in pieces during Phase 2, so the user needs the checklist on another device.
- If you have the Artifact tool: publish a checklist page with tick boxes (progress remembered), the Phase 2 instructions and download links.
- If you don't: generate a self-contained `checklist.html` the user can send to their phone.

---

## 4. Checklist specification

### Phase 1: Before the swap (on the Intel system)

1. **GPU check.** Detect the active display adapter with `Win32_VideoController`. 🔴 if only Intel graphics are found: "The 5800X has no integrated graphics. You need a dedicated GPU."
2. **System report.** Save CPU, board, BIOS version, RAM (`Win32_PhysicalMemory`: Speed vs ConfiguredClockSpeed, part numbers), GPU, disks (`Get-PhysicalDisk`), boot mode (`$env:firmware_type`), Secure Boot (`Confirm-SecureBootUEFI`) and TPM (`Get-Tpm`) to `reports\pre-swap.html` (or .txt). It is used for comparison in Phase 3.
3. **Back up important folders** (new step the user was offered; confirm they want it).
   - The user picks the source folders and an external destination.
   - Copy with `robocopy <src> <dst> /E /COPY:DAT /R:1 /W:1 /XJ`. **Copy only**, never mirror or move.
   - Afterwards, check the copy: compare file counts and total sizes, and optionally spot-check hashes. Report anything that doesn't match.
4. **Restore point.** Run `Enable-ComputerRestore -Drive "C:\"`, then `Checkpoint-Computer -Description "Pre-AM4 swap" -RestorePointType MODIFY_SETTINGS`. Note: Windows limits restore points to one per 24 hours by default, so tell the user if one was skipped.
5. **Windows activation check.**
   - Query `SoftwareLicensingProduct` (Windows ApplicationID `55c92734-d682-4d71-983e-d6ec3f16059f`, where PartialProductKey is not null) for `LicenseStatus` and `ProductKeyChannel` (Retail / OEM / Volume).
   - Button: open `ms-settings:activation`. The user must confirm it says **"activated with a digital license linked to your Microsoft account"**, which allows reactivation after a hardware change. 🟡 if the license is OEM or not linked, with an explanation.
6. **BitLocker / device encryption (critical).**
   - Detect with `Get-BitLockerVolume` and fall back to `manage-bde -status`, since Home editions may lack the module.
   - If any volume is encrypted:
     - a. Button to **save the recovery key** (`manage-bde -protectors -get C:`) to a file at a location the user picks. Strongly recommend USB, and tell them the key is also visible at account.microsoft.com/devices/recoverykey.
     - b. Button to **suspend** BitLocker until the user turns it back on: `Suspend-BitLocker -MountPoint C: -RebootCount 0` (fallback: `manage-bde -protectors -disable C: -RebootCount 0`).
   - Explain why: the TPM changes from Intel's (PTT) to AMD's (fTPM), so without this Windows will ask for the recovery key at boot.
7. **Storage controller mode (critical).**
   - Detect Intel RST / RAID mode: look for PnP devices named like *"Intel(R) Chipset SATA/PCIe RST Premium Controller"* or *"RAID"*, or the services `iaStorAC` / `iaStorAVC` running as the boot storage driver. Standard AHCI (`storahci`) or *"Standard NVM Express Controller"* (`stornvme`) means 🟢.
   - If RST/RAID is in use: 🔴. **Show guided steps; do not automate by default** (the user hasn't decided yet, so ask). The safe switch to AHCI:
     1. `bcdedit /set {current} safeboot minimal`
     2. Reboot into the BIOS and change SATA mode to AHCI.
     3. Windows boots into Safe Mode.
     4. Run `bcdedit /deletevalue {current} safeboot`.
     5. Reboot.
   - **Do this before uninstalling Intel RST.** Removing the RST driver while in RAID mode will stop Windows from booting.
8. **Driver backup.** `Export-WindowsDriver -Online -Destination <user-chosen folder>`.
9. **Intel software inventory.**
   - List installed programs from the registry Uninstall keys (HKLM, WOW6432Node and HKCU) where the name or publisher matches Intel. Examples: Rapid Storage Technology, Management Engine, Optane, Chipset Device Software, Graphics Command Center, Driver & Support Assistant.
   - The button opens `ms-settings:appsfeatures` so the user can uninstall. Never uninstall automatically.
   - Recommend uninstalling the Intel utilities. Keep the Intel GPU driver until the dedicated GPU is confirmed working, and RST until Step 7 is done.
10. **Get downloads ready on USB.** Buttons open the official pages; **check these URLs are current before using them**:
    - ASUS TUF GAMING B550-PRO support page: latest BIOS, plus the **CPU Support List** to see the minimum BIOS version for the Ryzen 7 5800X.
    - AMD chipset drivers: amd.com → Support → Drivers → Chipsets → AM4 → B550.
    - The user's GPU driver, if applicable.
11. **Windows Hello / passkeys warning.** Windows Hello PIN, face/fingerprint sign-in and passkeys stored on the device are tied to the TPM and will need setting up again. Make sure the user knows their **Microsoft account password**, not just their PIN.

### Phase 2: Hardware swap (manual tick boxes plus instructions; also in the phone checklist)

1. **BIOS update via BIOS FlashBack.**
   - B550 boards shipped before Zen 3 existed, so the board may need a BIOS update before a 5800X will boot.
   - The TUF B550-PRO has a BIOS FlashBack button that works **without a CPU installed**. Check the exact procedure on the ASUS manual or support page: USB format, the file rename tool, which USB port to use, and what the LED does.
2. **Anti-static precautions.** Unplug the PSU and discharge static before touching parts.
3. **CPU handling.** AM4 CPUs have pins on the bottom, unlike Intel. Lift the socket lever, line up the gold triangle with the socket marker, drop the chip in with no force, then close the lever.
4. **Cooler.** Confirm the AM4 bracket and use fresh thermal paste. The 5800X has a 105 W TDP and runs hot; a capable cooler is recommended and none comes in the box.
5. **RAM.** Use slots **A2 and B2** for two sticks (check the manual).
6. **Connections.** 8-pin CPU power (EPS), 24-pin power, front panel connectors, M.2 drive in the M.2 slot listed in the manual, GPU.
7. **First boot into the BIOS** (press Del):
   - **fTPM:** enable it (needed for Windows 11 and BitLocker).
   - **DOCP:** enable it so the RAM runs at its rated speed.
   - **Secure Boot:** enable it (Windows UEFI mode).
   - **CSM:** turn it off.
   - **SATA mode:** AHCI.
   - Save and exit.

### Phase 3: After the swap (back in Windows)

1. **BitLocker recovery prompt.** If one appears, enter the key saved in Phase 1.
2. **Install the AMD chipset driver** from USB. The button opens the folder or runs the installer, after confirmation.
3. **Hardware check.**
   - `Win32_Processor` shows the 5800X.
   - RAM `ConfiguredClockSpeed` is at rated speed (🟡 if at the default 2133/2400, which means DOCP is off).
   - `Get-Tpm` shows TPM present and ready.
   - Secure Boot is on.
4. **Resume BitLocker**, only after the TPM is confirmed ready: `Resume-BitLocker -MountPoint C:` (fallback: `manage-bde -protectors -enable C:`).
5. **Reactivate Windows.** The button opens `ms-settings:activation`, then guide the user through Troubleshoot → "I changed hardware on this device recently", signing in with the Microsoft account.
6. **Leftover Intel devices.**
   - List devices that are no longer present: `Get-PnpDevice` where Present is false and the manufacturer or name matches Intel.
   - Offer removal **one at a time, with confirmation**, using `pnputil /remove-device <InstanceId>`.
7. **Power plan.** Show `powercfg /list`. Balanced is recommended on Windows 11 with the AMD chipset driver.
8. **Windows Hello.** Remind the user to set up the PIN, sign-in options and passkeys again.
9. **Post-swap report.** Generate `reports\post-swap.html` and show a side-by-side comparison with the Phase 1 report.

---

## 5. Suggested project layout

```
AM4-Migration\
├── AM4Migration.ps1        # GUI + all checks/actions
├── AM4Migration.exe        # compiled via ps2exe
├── Run-AM4Migration.bat    # fallback elevated launcher
├── checklist.html          # phone checklist (if no Artifact tool)
├── state.json              # created at runtime
├── reports\                # pre-swap / post-swap reports
├── logs\                   # action logs
└── README.md               # how to run, what each phase does
```

---

## 6. Open questions to ask the user before building

1. Install location: the Desktop folder (default), or somewhere else? Should the result also be pushed to their GitHub repo `ekbudsock/claude-modpack` under `tools/am4-migration/`?
2. **Storage mode switch:** guided steps only (recommended) or a confirmed one-click automation?
3. Include the **"Back up important folders"** step? It was recommended.
4. Confirm the GPU, cooler and RAM details from Section 2.

---

## 7. Testing approach

- Build in stages:
  1. The read-only checks and the GUI.
  2. Have the user run Phase 1 checks and review the results with you.
  3. Add the actions.
- Test every action with a **dry run / preview mode** first, which shows the exact command without running it.
- Phase 3 can only be tested after the swap, so keep its checks defensive: handle missing modules and null results.

---

## 8. Background: why each critical step matters

- **Data safety:** the swap doesn't erase drives. Files are lost or locked out mainly through (a) BitLocker without a saved recovery key, (b) a boot failure from the storage mode, (c) physical accidents, or (d) a drive failing by chance. That is why the backup step, the BitLocker key and the storage mode check come first.
- **License:** a Windows 11 digital license linked to a Microsoft account can usually be reactivated after a motherboard change. An OEM license tied to the old board may not move over.
