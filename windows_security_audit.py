#!/usr/bin/env python3
"""Pegasus Security - local, consent-based Windows security audit.
Read-only checks. No credential access, keystrokes, screenshots, audio/video, persistence,
privilege changes, remote connections, or automatic uploads.
"""
import hashlib
import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

def run_readonly(command, timeout=12):
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                           shell=False, encoding="utf-8", errors="replace")
        return {"returncode": p.returncode, "output": (p.stdout or p.stderr).strip()[:12000]}
    except Exception as exc:
        return {"error": str(exc)[:300]}

def windows_audit():
    report = {
        "tool": "Pegasus Security local audit",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "computer": platform.node(),
        "os": platform.platform(),
        "notice": "Read-only local inventory. Review findings; this is not a malware verdict.",
    }
    if os.name != "nt":
        report["error"] = "This audit is designed for Windows."
        return report

    report["antivirus_defender"] = run_readonly([
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-MpComputerStatus | Select-Object AMServiceEnabled,AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | ConvertTo-Json -Compress"
    ])
    report["firewall_profiles"] = run_readonly([
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-NetFirewallProfile | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction | ConvertTo-Json -Compress"
    ])
    report["startup_entries"] = run_readonly([
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-CimInstance Win32_StartupCommand | Select-Object Name,Command,Location,User | ConvertTo-Json -Compress"
    ])
    report["running_processes"] = run_readonly([
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-Process | Select-Object ProcessName,Id,CPU,StartTime | ConvertTo-Json -Compress"
    ])
    report["network_connections"] = run_readonly(["netstat", "-ano"])

    folder = input("Optional folder to hash for a local integrity baseline (press Enter to skip): ").strip().strip('"')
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
            report["file_integrity"] = {"folder": str(root), "files_hashed": len(hashes),
                                        "limit": 5000, "sha256": hashes}
        else:
            report["file_integrity"] = {"error": "Folder not found or not accessible."}

    output = Path.cwd() / ("pegasus_security_report_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json")
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nAudit finished. Report saved locally to:")
    print(output)
    print("Review results carefully; unusual entries are not automatically malicious.")
    input("Press Enter to close...")

if __name__ == "__main__":
    if os.name != "nt":
        print("Please run this tool on Windows.")
        raise SystemExit(1)
    windows_audit()
