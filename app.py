import csv
import io
from html import escape
import json
from datetime import datetime, timedelta
from flask import Flask, request, render_template_string, redirect, url_for, flash, send_file
from pathlib import Path

app = Flask(__name__)
app.secret_key = "pegasus-security-demo"
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
AGENT = Path(__file__).with_name("windows_security_audit.py")

HTML = r"""
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pegasus Security</title>
<style>
:root{--bg:#080f1d;--panel:#111d30;--line:#263951;--muted:#9aacc3;--text:#eef5ff;--cyan:#52dfd0;--blue:#62aaff;--green:#7ce0a0;--amber:#ffd27a}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 80% 0,#142b43 0,transparent 35%),var(--bg);color:var(--text);font:15px Inter,system-ui,Arial}
header{padding:22px max(20px,calc((100% - 1160px)/2));border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;gap:12px}
.brand{font-size:21px;font-weight:850;letter-spacing:.5px}.brand span{color:var(--cyan)}.tag{font-size:11px;color:var(--muted);letter-spacing:1px}
main{max-width:1160px;margin:30px auto;padding:0 20px}.eyebrow{color:var(--cyan);font-size:12px;font-weight:800;letter-spacing:2px;text-transform:uppercase}
h1{font-size:clamp(30px,5vw,46px);margin:10px 0}.intro{max-width:760px;color:var(--muted);line-height:1.7}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:22px 0}.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:19px}
.card h2{font-size:17px;margin:0 0 10px}.card p{color:var(--muted);line-height:1.55;font-size:14px}.symbol{font-size:24px;color:var(--cyan);margin-bottom:8px}
.layout{display:grid;grid-template-columns:1.15fr .85fr;gap:15px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px;margin:15px 0}
.panel h2{font-size:18px;margin:0 0 12px}.muted{color:var(--muted);line-height:1.6}
button,.btn{display:inline-block;background:linear-gradient(90deg,#2478d4,#0e9d98);color:white;border:0;border-radius:9px;padding:11px 15px;font-weight:750;text-decoration:none;cursor:pointer}
input[type=file]{width:100%;background:#0a1526;color:var(--text);border:1px solid var(--line);padding:12px;border-radius:9px;margin:8px 0}
.notice{background:#102b35;border:1px solid #245d62;color:#c4fff1;padding:12px;border-radius:10px;margin:14px 0}
.warning{background:#332918;border:1px solid #6a5126;color:#ffe3a7;padding:12px;border-radius:10px;margin:14px 0}
table{border-collapse:collapse;width:100%;display:block;overflow-x:auto;font-size:13px}td,th{text-align:left;padding:9px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--cyan)}
footer{max-width:1160px;margin:25px auto;padding:20px;color:var(--muted);font-size:12px;border-top:1px solid var(--line)}
@media(max-width:780px){.grid{grid-template-columns:1fr 1fr}.layout{grid-template-columns:1fr}}@media(max-width:480px){.grid{grid-template-columns:1fr}}
</style></head><body>
<header><div class="brand">PEGASUS <span>SECURITY</span></div><div class="tag">DEFENSIVE WINDOWS AUDIT</div></header>
<main><div class="eyebrow">Protect · Inspect · Understand</div><h1>Know what is happening on your PC.</h1>
<p class="intro">A consent-based Windows security toolkit. Download the local audit utility to review Windows Defender, firewall profiles, startup entries, running processes, network connections, and Windows webcam/microphone privacy-access history where Windows exposes it. It can also review Defender threat history, optionally launch a user-confirmed Defender quick scan, and create a SHA-256 integrity baseline.</p>
<div class="notice">The audit runs on your Windows computer only when you launch it. Reports stay on your computer; nothing is uploaded to this website.</div>
{% with messages = get_flashed_messages() %}{% if messages %}{% for m in messages %}<div class="notice">{{m}}</div>{% endfor %}{% endif %}{% endwith %}
<div class="grid">
<div class="card"><div class="symbol">◈</div><h2>Windows protection</h2><p>Review Microsoft Defender and real-time protection status reported by Windows.</p></div>
<div class="card"><div class="symbol">⌁</div><h2>Startup & processes</h2><p>Inspect startup commands and running process names to spot entries you do not recognize.</p></div>
<div class="card"><div class="symbol">◎</div><h2>Network overview</h2><p>View active network connections and owning process IDs using the Windows netstat utility.</p></div>
<div class="card"><div class="symbol">◉</div><h2>Webcam & microphone privacy</h2><p>Review Windows per-app camera and microphone access timestamps when the operating system exposes them. This does not record or stream.</p></div>
<div class="card"><div class="symbol">⌕</div><h2>Spyware-risk review</h2><p>Inspect startup entries, process inventory, Defender threat history, and network activity for items worth investigating.</p></div>
<div class="card"><div class="symbol">⌗</div><h2>File integrity</h2><p>Optionally hash files in a folder you select to create a local SHA-256 baseline.</p></div>
<div class="card"><div class="symbol">▤</div><h2>Local reports</h2><p>Save a timestamped JSON report locally for your own review and comparison.</p></div>
<div class="card"><div class="symbol">✓</div><h2>Read-only checks</h2><p>No keylogging, password collection, camera/microphone recording, hidden monitoring, persistence, or automatic uploads.</p></div>
</div>
<div class="layout">
<section class="panel"><h2>Windows audit utility</h2><p class="muted">Download the Python utility, install Python 3 on Windows if needed, then run it yourself. It uses Windows built-in read-only commands and the Python standard library.</p><a class="btn" href="/download-agent">Download Windows audit tool</a><p class="muted" style="font-size:12px">Run from Command Prompt: <code>python windows_security_audit.py</code></p></section>
<section class="panel"><h2>Security review checklist</h2><p class="muted">Keep Windows and Defender updated, leave the firewall enabled, review unfamiliar startup entries, and investigate unexpected connections before taking action. Do not delete files or disable services based only on a name.</p></section>
</div>
<section class="panel"><h2>Optional CSV report viewer</h2><p class="muted">You can inspect a CSV export here (up to 2 MB). It is processed temporarily and not stored.</p>
<form method="post" action="/upload" enctype="multipart/form-data"><input type="file" name="file" accept=".csv,text/csv" required><button type="submit">Preview CSV</button></form>
{% if table %}{{table|safe}}{% endif %}</section>
</main><footer>Pegasus Security is a defensive helper, not a substitute for a reputable endpoint-protection product or professional incident response. Unfamiliar entries are not proof of compromise.</footer></body></html>
"""

def table_html(rows):
    if not rows: return ""
    cols = list(rows[0].keys())
    out = "<table><thead><tr>" + "".join("<th>"+escape(str(c))+"</th>" for c in cols) + "</tr></thead><tbody>"
    for row in rows[:20]:
        out += "<tr>" + "".join("<td>"+escape(str(row.get(c, ""))[:160])+"</td>" for c in cols) + "</tr>"
    return out + "</tbody></table>"

@app.get("/")
def index():
    return render_template_string(HTML, table="")

@app.get("/download-agent")
def download_agent():
    return send_file(AGENT, as_attachment=True, download_name="windows_security_audit.py", mimetype="text/x-python")

@app.post("/upload")
def upload():
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".csv"):
        flash("Please choose a CSV file.")
        return redirect(url_for("index"))
    try:
        content = f.stream.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(content))
        rows = list(reader)
        if not reader.fieldnames or len(reader.fieldnames) > 40 or len(rows) > 5000:
            raise ValueError("CSV needs headers and must be limited to 40 columns and 5,000 rows.")
        return render_template_string(HTML, table=table_html(rows))
    except Exception as exc:
        flash("Could not read CSV: " + str(exc)[:160])
        return redirect(url_for("index"))

@app.get("/healthz")
def health():
    return {"status":"ok","app":"Pegasus Security"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
