# Pegasus Security

A defensive, consent-based Windows security dashboard and local audit utility.

## Features
- Local read-only review of Microsoft Defender status and Windows Firewall profiles.
- Startup command and running-process inventory.
- Active network connection overview using Windows `netstat`.
- Optional SHA-256 file-integrity baseline for a folder the user selects.
- Timestamped JSON report saved on the user's own computer.
- Optional temporary CSV preview in the web dashboard.

## Run the Windows audit tool
1. Install Python 3 on Windows.
2. Download `windows_security_audit.py` from the dashboard or repository.
3. Open Command Prompt in the download folder.
4. Run: `python windows_security_audit.py`
5. Review the report saved in the current folder.

The utility runs only when launched by the computer's owner. It does not collect credentials, log keystrokes, record camera/microphone, capture screenshots, install persistence, change accounts or upload reports. File hashing is optional and limited to 5,000 files in a folder chosen by the user.

## Run the dashboard locally
```bash
pip install -r requirements.txt
python app.py
```

## Render
- Runtime: Python
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app`
- Health check: `/healthz`

CSV uploads are processed in memory and not persisted. This is a helper, not a replacement for endpoint protection or professional incident response.
