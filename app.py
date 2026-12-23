import csv
import io
from html import escape
import json
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, request, render_template_string, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "pegasus-data-lab-demo"
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

HTML = r"""
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pegasus Data Lab</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{--bg:#0b1220;--panel:#121d30;--line:#26364e;--muted:#91a4bd;--text:#edf4ff;--blue:#5aa9ff;--cyan:#4de0d0}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(135deg,#0b1220,#101b2c);color:var(--text);font:15px Inter,system-ui,Arial}
header{padding:24px max(22px,calc((100% - 1180px)/2));border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;gap:12px}
.brand{font-weight:800;font-size:20px;letter-spacing:.3px}.brand span{color:var(--cyan)}.tag{color:var(--muted);font-size:12px}
main{max-width:1180px;margin:28px auto;padding:0 20px}.hero{padding:24px 0 18px}.eyebrow{color:var(--cyan);font-size:12px;font-weight:700;letter-spacing:1.8px;text-transform:uppercase}
h1{font-size:clamp(28px,5vw,42px);margin:10px 0}.hero p{color:var(--muted);max-width:720px;line-height:1.6}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:20px 0}.panel,.metric{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px}
.metric small{color:var(--muted)}.metric strong{display:block;font-size:28px;margin-top:8px}
.layout{display:grid;grid-template-columns:1.35fr .9fr;gap:16px}.panel h2{font-size:17px;margin:0 0 14px}.muted{color:var(--muted)}.actions{display:flex;gap:10px;flex-wrap:wrap;margin:12px 0}
button,.btn{background:linear-gradient(90deg,#2478d4,#16a9a1);color:white;border:0;padding:10px 14px;border-radius:9px;font-weight:700;cursor:pointer;text-decoration:none}
input[type=file],textarea{width:100%;background:#0b1525;color:var(--text);border:1px solid var(--line);padding:12px;border-radius:9px;margin:8px 0}
table{width:100%;border-collapse:collapse;font-size:13px;display:block;overflow-x:auto}th,td{text-align:left;padding:9px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--cyan)}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1525;padding:12px;border-radius:9px;color:#c9dcf5}
.notice{padding:11px 13px;border:1px solid #245d62;background:#102b35;border-radius:10px;color:#bdf8ee;margin:12px 0}
footer{max-width:1180px;margin:30px auto;padding:20px;color:var(--muted);font-size:12px;border-top:1px solid var(--line)}
@media(max-width:850px){.grid{grid-template-columns:repeat(2,1fr)}.layout{grid-template-columns:1fr}}@media(max-width:460px){.grid{grid-template-columns:1fr 1fr}.metric strong{font-size:23px}}
</style></head><body>
<header><div class="brand">PEGASUS <span>DATA LAB</span></div><div class="tag">LEARNING ENVIRONMENT · SYNTHETIC DATA ONLY</div></header>
<main><section class="hero"><div class="eyebrow">Data engineering playground</div><h1>Turn raw data into useful insights.</h1>
<p>Explore a safe, hands-on data workflow using generated device telemetry or your own CSV dataset: ingest, inspect, clean, query and visualize. No device monitoring or personal-data collection is performed.</p></section>
{% with messages = get_flashed_messages() %}{% if messages %}{% for m in messages %}<div class="notice">{{m}}</div>{% endfor %}{% endif %}{% endwith %}
<section class="grid">
<div class="metric"><small>Rows in workspace</small><strong>{{stats.rows}}</strong></div>
<div class="metric"><small>Columns detected</small><strong>{{stats.cols}}</strong></div>
<div class="metric"><small>Missing cells</small><strong>{{stats.missing}}</strong></div>
<div class="metric"><small>Duplicate rows</small><strong>{{stats.duplicates}}</strong></div>
</section>
<div class="layout"><section class="panel"><h2>Telemetry overview</h2><canvas id="chart" height="120"></canvas><div class="muted" style="font-size:12px;margin-top:8px">Illustrative synthetic readings by hour.</div></section>
<section class="panel"><h2>1. Ingest a CSV file</h2><p class="muted">Upload a CSV up to 2 MB. Data is processed in memory for this session and is not saved as a permanent record.</p>
<form method="post" action="/upload" enctype="multipart/form-data"><input type="file" name="file" accept=".csv,text/csv" required><button type="submit">Upload and profile</button></form>
<div class="actions"><a class="btn" href="/sample">Reload sample dataset</a><form method="post" action="/clean"><button type="submit">Clean dataset</button></form></div>
</section></div>
<section class="panel" style="margin-top:16px"><h2>2. Data preview</h2><div class="muted">First 10 rows of the active dataset</div>{{table|safe}}</section>
<div class="layout" style="margin-top:16px"><section class="panel"><h2>3. Data quality report</h2>{{quality|safe}}</section>
<section class="panel"><h2>4. SQL practice (read-only)</h2><p class="muted">Query the synthetic <code>telemetry</code> table. Only read-only SELECT queries are accepted.</p>
<form method="post" action="/sql"><textarea name="query" rows="4">SELECT region, AVG(temperature_c) AS avg_temp FROM telemetry GROUP BY region;</textarea><button type="submit">Run SQL query</button></form>{% if sql_result %}{{sql_result|safe}}{% endif %}</section></div>
</main><footer>Pegasus Data Lab is an educational analytics demo. All default records are synthetic. Uploaded CSV data is not retained between requests or server restarts.</footer>
<script>
const labels={{labels|safe}}, values={{values|safe}};
new Chart(document.getElementById('chart'),{type:'line',data:{labels,datasets:[{label:'Average temperature (°C)',data:values,borderColor:'#4de0d0',backgroundColor:'rgba(77,224,208,.12)',fill:true,tension:.35}]},options:{plugins:{legend:{labels:{color:'#dceaff'}}},scales:{x:{ticks:{color:'#91a4bd'},grid:{color:'#26364e'}},y:{ticks:{color:'#91a4bd'},grid:{color:'#26364e'}}}}});
</script></body></html>
"""

SAMPLE = [
 {"timestamp": (datetime(2026, 1, 1) + timedelta(hours=i)).isoformat(timespec="minutes"),
  "device_id": f"SIM-{(i%8)+1:03d}", "region": ["Lagos","Abuja","Port Harcourt","Kano"][i%4],
  "temperature_c": round(22 + (i%9)*0.8, 1), "battery_pct": 100-(i*3%75),
  "status": ["online","online","idle","online"][i%4]}
 for i in range(24)
]
DATA = SAMPLE[:]

def as_table(rows):
    if not rows: return "<p class='muted'>No rows to display.</p>"
    cols = list(rows[0].keys())
    out = "<table><thead><tr>" + "".join(f"<th>{escape(str(c))}</th>" for c in cols) + "</tr></thead><tbody>"
    for row in rows[:10]:
        out += "<tr>" + "".join(f"<td>{escape(str(row.get(c,''))[:100])}</td>" for c in cols) + "</tr>"
    return out + "</tbody></table>"

def summary(rows):
    cols = list(rows[0].keys()) if rows else []
    missing = sum(1 for r in rows for c in cols if r.get(c) in (None, ""))
    serialized = [tuple(str(r.get(c,"")) for c in cols) for r in rows]
    return {"rows":len(rows),"cols":len(cols),"missing":missing,"duplicates":len(serialized)-len(set(serialized))}

def page(sql_result=""):
    s = summary(DATA)
    quality = "<table><tr><th>Column</th><th>Missing</th><th>Type sample</th></tr>"
    for c in (list(DATA[0]) if DATA else []):
        vals=[r.get(c,"") for r in DATA]
        sample=next((v for v in vals if v not in ("",None)),"—")
        quality += f"<tr><td>{c}</td><td>{sum(v in ('',None) for v in vals)}</td><td>{type(sample).__name__}</td></tr>"
    quality += "</table>"
    labels=[str(i).zfill(2)+":00" for i in range(0,24,3)]
    values=[round(sum(float(r["temperature_c"]) for r in DATA[i:i+3])/max(1,len(DATA[i:i+3])),1) for i in range(0,min(len(DATA),24),3)] if DATA and "temperature_c" in DATA[0] else [0]*8
    return render_template_string(HTML, stats=s, table=as_table(DATA), quality=quality,
      labels=json.dumps(labels[:len(values)]), values=json.dumps(values), sql_result=sql_result)

@app.get("/")
def index(): return page()

@app.get("/sample")
def sample():
    global DATA
    DATA = SAMPLE[:]
    flash("Synthetic sample dataset loaded.")
    return redirect(url_for("index"))

@app.post("/upload")
def upload():
    global DATA
    f=request.files.get("file")
    if not f or not f.filename.lower().endswith(".csv"):
        flash("Please choose a CSV file."); return redirect(url_for("index"))
    try:
        content=f.stream.read().decode("utf-8-sig")
        reader=csv.DictReader(io.StringIO(content))
        rows=list(reader)
        if not reader.fieldnames or not rows: raise ValueError("CSV must contain a header and at least one data row.")
        if len(reader.fieldnames)>40 or len(rows)>5000: raise ValueError("For this demo, limit files to 40 columns and 5,000 rows.")
        DATA=[{str(k): (v or "").strip() for k,v in row.items() if k is not None} for row in rows]
        flash(f"Loaded {len(DATA)} rows and {len(DATA[0])} columns into the temporary workspace.")
    except Exception as e: flash("Could not read CSV: " + str(e)[:180])
    return redirect(url_for("index"))

@app.post("/clean")
def clean():
    global DATA
    before=len(DATA)
    seen=set(); cleaned=[]
    for row in DATA:
        normalized={k:(v.strip() if isinstance(v,str) else v) for k,v in row.items()}
        key=tuple(sorted((k,str(v)) for k,v in normalized.items()))
        if key not in seen:
            seen.add(key); cleaned.append(normalized)
    DATA=cleaned
    flash(f"Cleaning complete: removed {before-len(DATA)} duplicate rows and trimmed text values.")
    return redirect(url_for("index"))

@app.post("/sql")
def sql():
    query=request.form.get("query","").strip()
    if not query.lower().startswith("select") or ";" in query or any(x in query.lower() for x in ("insert ","update ","delete ","drop ","alter ","attach ","pragma ")):
        return page("<div class='notice'>Only one read-only SELECT statement is allowed.</div>")
    try:
        con=sqlite3.connect(":memory:")
        cols=list(DATA[0].keys()) if DATA else []
        if not cols: raise ValueError("No dataset loaded.")
        con.execute("CREATE TABLE telemetry ("+",".join('"'+c.replace('"','')+'" TEXT' for c in cols)+")")
        names=",".join('"'+c.replace('"','')+'"' for c in cols)
        con.executemany("INSERT INTO telemetry ("+names+") VALUES ("+",".join("?" for _ in cols)+")",
                        [[str(row.get(c,"")) for c in cols] for row in DATA])
        con.execute("PRAGMA query_only=ON")
        cur=con.execute(query)
        result=cur.fetchmany(100)
        headings=[d[0] for d in cur.description or []]
        html="<table><tr>"+"".join("<th>"+escape(str(h))+"</th>" for h in headings)+"</tr>"
        for row in result: html+="<tr>"+"".join("<td>"+escape(str(v))+"</td>" for v in row)+"</tr>"
        html+="</table><p class='muted'>Returned "+str(len(result))+" row(s), capped at 100.</p>"
        con.close()
        return page(html)
    except Exception as e:
        return page("<div class='notice'>SQL error: "+str(e)[:200]+"</div>")

@app.get("/healthz")
def health(): return {"status":"ok","app":"Pegasus Data Lab"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
