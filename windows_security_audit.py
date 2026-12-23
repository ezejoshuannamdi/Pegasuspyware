#!/usr/bin/env python3
"""Pegasus Security - transparent, local Windows privacy and security audit.

Read-only inventory plus an explicitly user-confirmed Microsoft Defender quick scan.
No recording, keylogging, credential access, screenshots, stealth, persistence,
remote control, privilege changes, or automatic report uploads.
"""
import hashlib
import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

def run_readonly(command, timeout=20):
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                           shell=False, encoding="utf-8", errors="replace")
        return {"returncode": p.returncode, "output": (p.stdout or p.stderr).strip()[:16000]}
    except Exception as exc:
        return {"error": str(exc)[:300]}

def ps(script, timeout=20):
    return run_readonly(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "RemoteSigned", "-Command", script], timeout)

def privacy_access_audit():
    # Windows records per-app webcam/microphone permission usage timestamps here.
    script = r"""
$roots = @(
 @{name='webcam'; path='HKCU:\Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam'},
 @{name='microphone'; path='HKCU:\Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone'}
)
$result = foreach ($root in $roots) {
  if (Test-Path $root.path) {
    Get-ChildItem -Path $root.path -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
      $item = Get-ItemProperty -LiteralPath $_.PSPath -ErrorAction SilentlyContinue
      if ($item) {
        $start = $item.LastUsedTimeStart
        $stop = $item.LastUsedTimeStop
        if ($null -ne $start -or $null -ne $stop -or $_.PSChildName -eq 'NonPackaged') {
          [pscustomobject]@{device=$root.name; app=$_.PSChildName; last_used_start=$start; last_used_stop=$stop; registry_path=$_.Name}
        }
      }
    }
  }
}
$result | ConvertTo-Json -Depth 4 -Compress
"""
    return ps(script)

def defender_threat_audit():
    return ps("Get-MpThreatDetection | Select-Object ThreatID,DetectionTime,ActionSuccess,Resources | ConvertTo-Json -Depth 4 -Compress")

def windows_audit():
    report = {
        "tool": "Pegasus Security local privacy and security audit",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "computer": platform.node(),
        "os": platform.platform(),
        "notice": "Local read-only inventory. Windows privacy timestamps may be unavailable or incomplete and do not prove live camera/mic use.",
    }
    if os.name != "nt":
        report["error"] = "This audit is designed for Windows."
        return report

    report["antivirus_defender"] = ps(
        "Get-MpComputerStatus | Select-Object AMServiceEnabled,AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | ConvertTo-Json -Compress")
    report["firewall_profiles"] = ps(
        "Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction | ConvertTo-Json -Compress")
    report["startup_entries"] = ps(
        "Get-CimInstance Win32_StartupCommand | Select-Object Name,Command,Location,User | ConvertTo-Json -Depth 3 -Compress")
    report["running_processes"] = ps(
        "Get-Process | Select-Object ProcessName,Id,CPU,StartTime | ConvertTo-Json -Depth 3 -Compress")
    report["network_connections"] = run_readonly(["netstat", "-ano"])
    report["webcam_microphone_privacy_access"] = privacy_access_audit()
    report["defender_detected_threat_history"] = defender_threat_audit()

    print("\nOptional: run a Microsoft Defender quick scan now? This is visible and initiated only after your confirmation.")
    answer = input("Type SCAN to start, or press Enter to skip: ").strip()
    if answer == "SCAN":
        report["defender_quick_scan"] = ps("Start-MpScan -ScanType QuickScan; Get-MpComputerStatus | Select-Object QuickScanStartTime,QuickScanEndTime | ConvertTo-Json -Compress", timeout=900)
    else:
        report["defender_quick_scan"] = {"status": "Skipped by user"}

    folder = input("\nOptional folder to hash for a local integrity baseline (press Enter to skip): ").strip().strip('"')
    if folder:
        root = Path(folder).expanduser()
        hashes = []
        if root.is_dir():
            for path in root.rglob("*"):
                if len(hashes) >= 5000:
                    break
                try:
                    if path.is_file() and not path.is_symlink():
                        digest = hashlib.sha256()
                        with path.open("rb") as stream:
                            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                                digest.update(chunk)
                        hashes.append({"path": str(path), "sha256": digest.hexdigest()})
                except (OSError, PermissionError):
                    continue
            report["file_integrity"] = {"folder": str(root), "files_hashed": len(hashes), "limit": 5000, "sha256": hashes}
        else:
            report["file_integrity"] = {"error": "Folder not found or not accessible."}

    output = Path.cwd() / ("pegasus_security_report_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json")
    output.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print("\nAudit finished. Report saved locally to:")
    print(output)
    print("Review unfamiliar apps and entries carefully; timestamps and names are not a malware verdict.")
    input("Press Enter to close...")

if __name__ == "__main__":
    if os.name != "nt":
        print("Please run this tool on Windows.")
        raise SystemExit(1)
    windows_audit()
