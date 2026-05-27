#!/usr/bin/env python3
"""FastAPI backend for the VPS Operations Dashboard."""

import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse

SCRIPT_DIR    = Path(__file__).parent
HEALTH_SCRIPT = SCRIPT_DIR / "health_check.py"
AI_SCRIPT     = SCRIPT_DIR / "ai_summary.py"
DASHBOARD_HTML = SCRIPT_DIR / "dashboard.html"
LOGS_DIR      = SCRIPT_DIR / "logs"
AI_LOG        = LOGS_DIR / "ai_reports.log"

ANSI_RE = re.compile(r"\033\[[0-9;]*[mA-Za-z]")

app = FastAPI(title="VPS Operations Dashboard", version="1.0.0")


# ── helpers ───────────────────────────────────────────────────────────────────

def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def run_script(script: Path, timeout: int = 120) -> tuple[str, int]:
    result = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    clean = strip_ansi(result.stdout + (result.stderr if result.returncode != 0 else ""))
    return clean.strip(), result.returncode


def parse_health(text: str) -> dict:
    """Parse health_check.py plain-text output into structured JSON."""

    # ── CPU ──────────────────────────────────────────────────────
    cpu: dict = {}
    m = re.search(r"CPU Usage\s*:\s*([\d.]+)%", text)
    if m:
        cpu["pct"] = float(m.group(1))
    m = re.search(r"Load Avg\s*:\s*([\d.]+)\s*\(1m\)\s*([\d.]+)\s*\(5m\)\s*([\d.]+)\s*\(15m\)", text)
    if m:
        cpu["load_1m"], cpu["load_5m"], cpu["load_15m"] = float(m.group(1)), float(m.group(2)), float(m.group(3))
    m = re.search(r"CPU Cores\s*:\s*(\d+)", text)
    if m:
        cpu["cores"] = int(m.group(1))

    # ── RAM (2-space indent distinguishes from Disk's 4-space) ───
    ram: dict = {}
    m = re.search(r"^  Total\s+:\s+([\d.]+)\s+GB", text, re.MULTILINE)
    if m:
        ram["total_gb"] = float(m.group(1))
    m = re.search(r"^  Used\s+:\s+([\d.]+)\s+GB\s+\(([\d.]+)%\)", text, re.MULTILINE)
    if m:
        ram["used_gb"] = float(m.group(1))
        ram["pct"]     = float(m.group(2))
    m = re.search(r"^  Available\s*:\s*([\d.]+)\s+GB", text, re.MULTILINE)
    if m:
        ram["available_gb"] = float(m.group(1))

    # ── Disk (4-space indent under "Mount /") ────────────────────
    disk: dict = {}
    m = re.search(r"^    Total\s*:\s*([\d.]+)\s+GB", text, re.MULTILINE)
    if m:
        disk["total_gb"] = float(m.group(1))
    m = re.search(r"^    Used\s*:\s*([\d.]+)\s+GB\s+\(([\d.]+)%\)", text, re.MULTILINE)
    if m:
        disk["used_gb"] = float(m.group(1))
        disk["pct"]     = float(m.group(2))
    m = re.search(r"^    Free\s*:\s*([\d.]+)\s+GB", text, re.MULTILINE)
    if m:
        disk["free_gb"] = float(m.group(1))

    # ── Uptime / host ─────────────────────────────────────────────
    m = re.search(r"Uptime\s*:\s*(.+)", text)
    uptime = m.group(1).strip() if m else None
    m = re.search(r"Boot Time\s*:\s*(.+)", text)
    boot_time = m.group(1).strip() if m else None
    m = re.search(r"Hostname\s*:\s*(\S+)", text)
    hostname = m.group(1) if m else None

    # ── Services (● name lines) ───────────────────────────────────
    services = re.findall(r"●\s+(\S+)", text)

    # ── Listening ports (reformatted LISTEN lines) ────────────────
    ports: list[dict] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("LISTEN"):
            parts = stripped.split()
            if len(parts) >= 2:
                ports.append({
                    "proto":   parts[0],
                    "local":   parts[1],
                    "process": " ".join(parts[2:]) if len(parts) > 2 else "—",
                })

    # ── Recent errors ─────────────────────────────────────────────
    errors: list[str] = []
    err_section = re.search(r"Recent Error Logs.*?\n[-─ ]+\n(.*?)(?=\n[-─]{10}|\Z)", text, re.DOTALL)
    if err_section:
        raw_errs = err_section.group(1).strip()
        if "No errors found" not in raw_errs:
            errors = [l.strip() for l in raw_errs.splitlines()
                      if l.strip() and "error(s) found" not in l]

    return {
        "cpu":        cpu,
        "ram":        ram,
        "disk":       disk,
        "uptime":     uptime,
        "boot_time":  boot_time,
        "hostname":   hostname,
        "services":   services,
        "ports":      ports,
        "errors":     errors,
        "scanned_at": datetime.now().isoformat(),
    }


def read_log_entries() -> list[dict]:
    """Return all valid JSON entries from ai_reports.log."""
    if not AI_LOG.exists():
        return []
    content = AI_LOG.read_text(errors="replace")
    entries: list[dict] = []
    for chunk in re.split(r"\n─{10,}\n", content):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            entries.append(json.loads(chunk))
        except json.JSONDecodeError:
            pass
    return entries


# ── routes ────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    if DASHBOARD_HTML.exists():
        return FileResponse(DASHBOARD_HTML)
    return PlainTextResponse("VPS Dashboard is alive")


@app.get("/api/health")
async def api_health():
    if not HEALTH_SCRIPT.exists():
        raise HTTPException(status_code=500, detail="health_check.py not found")
    try:
        output, rc = run_script(HEALTH_SCRIPT, timeout=30)
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="health_check.py timed out after 30s")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    if rc != 0:
        raise HTTPException(status_code=500, detail=f"health_check.py exited with code {rc}")
    return JSONResponse(content=parse_health(output))


@app.get("/api/summary")
async def api_summary():
    entries = read_log_entries()
    if not entries:
        raise HTTPException(status_code=404, detail="No AI summary entries found")
    return JSONResponse(content=entries[-1])


@app.post("/api/trigger")
async def api_trigger():
    results: dict = {}
    wall_start = time.time()

    for label, script in [("health_check", HEALTH_SCRIPT), ("ai_summary", AI_SCRIPT)]:
        if not script.exists():
            results[label] = {"status": "NOT_FOUND"}
            continue
        t0 = time.time()
        try:
            _, rc = run_script(script, timeout=180)
            results[label] = {
                "status":    "SUCCESS" if rc == 0 else f"FAILED (exit {rc})",
                "elapsed_s": round(time.time() - t0, 2),
            }
        except subprocess.TimeoutExpired:
            results[label] = {"status": "TIMED_OUT", "elapsed_s": round(time.time() - t0, 2)}
        except Exception as exc:
            results[label] = {"status": "ERROR", "detail": str(exc)}

    overall = "SUCCESS" if all(v["status"] == "SUCCESS" for v in results.values()) else "PARTIAL_FAILED"
    return JSONResponse(content={
        "overall":      overall,
        "elapsed_s":    round(time.time() - wall_start, 2),
        "results":      results,
        "triggered_at": datetime.now().isoformat(),
    })


@app.get("/api/logs")
async def api_logs():
    entries = read_log_entries()
    last_20 = entries[-20:]
    return JSONResponse(content={
        "total":   len(entries),
        "count":   len(last_20),
        "entries": last_20,
    })
