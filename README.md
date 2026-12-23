# Pegasus Data Lab

A safe, educational data-engineering dashboard using synthetic device telemetry. Features include CSV ingestion, data profiling, duplicate removal, read-only SQL practice, and a simple analytics chart.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

## Deploy on Render

- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Health check: `/healthz`

All sample records are synthetic. CSV uploads are processed in memory and are not persisted. This project does not collect data from devices or provide surveillance functionality.
