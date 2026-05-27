#!/usr/bin/env python3
"""AI Summary Layer — runs health_check.py and sends the report to Cerebras for analysis."""

import subprocess
import sys
import os
import re
import json
from datetime import datetime
from pathlib import Path


# ── auto-install required packages ───────────────────────────────────────────

def install_packages() -> None:
    required = {"cerebras.cloud.sdk": "cerebras-cloud-sdk", "dotenv": "python-dotenv"}
    for module, package in required.items():
        try:
            __import__(module)
        except ImportError:
            print(f"  Installing {package}...", end=" ", flush=True)
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", package, "-q",
                 "--break-system-packages", "--ignore-installed"]
            )
            print("done")

install_packages()

from cerebras.cloud.sdk import Cerebras  # noqa: E402
from dotenv import load_dotenv           # noqa: E402


# ── constants ─────────────────────────────────────────────────────────────────

SCRIPT_DIR    = Path(__file__).parent
ENV_FILE      = SCRIPT_DIR / ".env"
LOGS_DIR      = SCRIPT_DIR / "logs"
LOG_FILE      = LOGS_DIR / "ai_reports.log"
HEALTH_SCRIPT = SCRIPT_DIR / "health_check.py"
MODEL         = "gpt-oss-120b"

RESET  = "\033[0m"
BOLD   = "\033[1m"
RED    = "\033[31m"
YELLOW = "\033[33m"
GREEN  = "\033[32m"
CYAN   = "\033[36m"
BLUE   = "\033[34m"

ANSI_RE = re.compile(r"\033\[[0-9;]*[mA-Za-z]")


# ── system prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are a friendly assistant explaining a server health report to a non-technical person.
Respond ONLY with a valid JSON object — no markdown, no extra text.

Required JSON structure:
{
  "what_is_happening": "2-3 plain sentences describing the server state as if explaining to a friend. No jargon. No technical terms.",
  "problems": ["problem 1 in plain English", "problem 2 in plain English"],
  "recommended_action": "One clear, safe action in simple everyday language. No command-line instructions. No jargon."
}

Rules:
- Write as if talking to someone who has never used a server before
- Use plain language: 'computer memory' instead of RAM, 'storage space' instead of disk, 'programs running' instead of services or processes
- 'problems' must be a JSON array — use [] if everything looks fine
- Only flag genuine issues that a non-technical person should actually worry about
- If the server is healthy, say so clearly and reassuringly
- 'recommended_action' must be one plain sentence with no commands, no bullet points, no jargon"""


# ── step 1 — load API key ─────────────────────────────────────────────────────

def load_api_key() -> str:
    key = ""
    if ENV_FILE.exists():
        with open(ENV_FILE) as f:
            for line in f:
                line = line.strip()
                if line.startswith("CEREBRAS_API_KEY="):
                    key = line.split("=", 1)[1].strip()
                    break
    if not key:
        load_dotenv(ENV_FILE, override=True)
        key = os.getenv("CEREBRAS_API_KEY", "").strip()
    if not key:
        raise EnvironmentError(
            "CEREBRAS_API_KEY is not set.\n"
            f"  → Create {ENV_FILE} with:\n"
            "       CEREBRAS_API_KEY=csk-your-key-here\n"
            "  → Or export it as an environment variable."
        )
    return key


# ── step 2 — run health_check.py ─────────────────────────────────────────────

def run_health_check() -> str:
    """Execute health_check.py and return its output as clean plain text."""
    if not HEALTH_SCRIPT.exists():
        raise FileNotFoundError(f"health_check.py not found at {HEALTH_SCRIPT}")

    result = subprocess.run(
        [sys.executable, str(HEALTH_SCRIPT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    raw   = result.stdout + (result.stderr if result.returncode != 0 else "")
    clean = ANSI_RE.sub("", raw).strip()

    if not clean:
        raise ValueError("health_check.py returned no output.")
    return clean


# ── step 2b — parse metrics ───────────────────────────────────────────────────

def parse_metrics(health_report: str) -> dict:
    """Extract CPU, RAM, and Disk numbers from the stripped health check text."""
    m = {}

    # CPU usage %
    cpu = re.search(r"CPU Usage\s*:\s*([\d.]+)%", health_report)
    if cpu:
        m["cpu_pct"] = float(cpu.group(1))

    # RAM — health_check.py prints "  Total     : X.XX GB" (2-space indent)
    ram_total = re.search(r"^  Total\s+:\s+([\d.]+)\s+GB", health_report, re.MULTILINE)
    ram_used  = re.search(r"^  Used\s+:\s+([\d.]+)\s+GB\s+\(([\d.]+)%\)", health_report, re.MULTILINE)
    if ram_total:
        m["ram_total_gb"] = float(ram_total.group(1))
    if ram_used:
        m["ram_used_gb"] = float(ram_used.group(1))
        m["ram_pct"]     = float(ram_used.group(2))

    # Disk — health_check.py prints "    Total : X.X GB" (4-space indent under "Mount /")
    disk_total = re.search(r"^    Total\s*:\s+([\d.]+)\s+GB", health_report, re.MULTILINE)
    disk_used  = re.search(r"^    Used\s*:\s+([\d.]+)\s+GB\s+\(([\d.]+)%\)", health_report, re.MULTILINE)
    if disk_total:
        m["disk_total_gb"] = float(disk_total.group(1))
    if disk_used:
        m["disk_used_gb"] = float(disk_used.group(1))
        m["disk_pct"]     = float(disk_used.group(2))

    return m


# ── step 3 — call Cerebras ────────────────────────────────────────────────────

def get_ai_summary(health_report: str, api_key: str) -> dict:
    """Send the health report to Cerebras and return structured JSON analysis."""
    client = Cerebras(api_key=api_key)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Analyze this server health report and respond with the required JSON:\n\n"
                    + health_report
                ),
            },
        ],
        response_format={"type": "json_object"},
        max_completion_tokens=1024,
        temperature=0.2,
    )

    raw_text = response.choices[0].message.content.strip()

    if raw_text.startswith("```"):
        raw_text = re.sub(r"^```[a-z]*\n?", "", raw_text)
        raw_text = re.sub(r"\n?```$", "", raw_text.strip())

    data = json.loads(raw_text)

    # Tolerate old schema ("summary") from cached responses
    if "summary" in data and "what_is_happening" not in data:
        data["what_is_happening"] = data.pop("summary")
    if "what_is_happening" not in data:
        data["what_is_happening"] = ""
    if "problems" not in data:
        data["problems"] = []
    elif isinstance(data["problems"], str):
        data["problems"] = [data["problems"]] if data["problems"] else []

    return data


# ── step 4 — pretty-print ─────────────────────────────────────────────────────

def _usage_bar(pct: float, warn: float = 70.0, crit: float = 90.0, width: int = 20) -> str:
    filled = round(pct / 100 * width)
    bar    = "█" * filled + "░" * (width - filled)
    color  = RED if pct >= crit else YELLOW if pct >= warn else GREEN
    return f"{color}{bar}{RESET}", color


def print_summary(analysis: dict, metrics: dict) -> None:
    width = 62
    ts    = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(f"\n{BOLD}{CYAN}{'═' * width}{RESET}")
    print(f"{BOLD}{CYAN}  AI Health Analysis  ·  {MODEL}  ·  {ts}{RESET}")
    print(f"{BOLD}{CYAN}{'═' * width}{RESET}")

    # ── SERVER SNAPSHOT ──────────────────────────────────────────
    print(f"\n{BOLD}{BLUE}  SERVER SNAPSHOT{RESET}")
    print(f"  {'─' * 58}")

    if "cpu_pct" in metrics:
        pct        = metrics["cpu_pct"]
        free       = 100.0 - pct
        bar, color = _usage_bar(pct, warn=70, crit=90)
        print(f"  CPU   {bar}  {color}{BOLD}{pct:.1f}%{RESET} used  |  {free:.1f}% free")

    if "ram_used_gb" in metrics and "ram_total_gb" in metrics:
        pct        = metrics["ram_pct"]
        free       = 100.0 - pct
        used_gb    = metrics["ram_used_gb"]
        total_gb   = metrics["ram_total_gb"]
        free_gb    = round(total_gb - used_gb, 2)
        bar, color = _usage_bar(pct, warn=75, crit=90)
        print(f"  RAM   {bar}  {color}{BOLD}{pct:.1f}%{RESET} used  |  {free:.1f}% free")
        print(f"        {'·' * 20}   {used_gb:.1f} GB used of {total_gb:.1f} GB  |  {free_gb:.1f} GB free")

    if "disk_used_gb" in metrics and "disk_total_gb" in metrics:
        pct        = metrics["disk_pct"]
        free       = 100.0 - pct
        used_gb    = metrics["disk_used_gb"]
        total_gb   = metrics["disk_total_gb"]
        free_gb    = round(total_gb - used_gb, 1)
        bar, color = _usage_bar(pct, warn=80, crit=90)
        print(f"  Disk  {bar}  {color}{BOLD}{pct:.1f}%{RESET} used  |  {free:.1f}% free")
        print(f"        {'·' * 20}   {used_gb:.1f} GB used of {total_gb:.1f} GB  |  {free_gb:.1f} GB free")

    print(f"  {'─' * 58}")

    # ── WHAT IS HAPPENING ────────────────────────────────────────
    print(f"\n{BOLD}{BLUE}  WHAT IS HAPPENING{RESET}")
    for sentence in re.split(r"(?<=[.!?])\s+", analysis.get("what_is_happening", "").strip()):
        if sentence:
            print(f"  {sentence}")

    # ── POSSIBLE PROBLEMS ────────────────────────────────────────
    problems = analysis.get("problems", [])
    print(f"\n{BOLD}{BLUE}  POSSIBLE PROBLEMS{RESET}")
    if problems:
        for p in problems:
            print(f"  {RED}⚠  {p}{RESET}")
    else:
        print(f"  {GREEN}✓  Everything looks good — no problems found.{RESET}")

    # ── RECOMMENDED ACTION ───────────────────────────────────────
    print(f"\n{BOLD}{BLUE}  RECOMMENDED ACTION{RESET}")
    print(f"  {YELLOW}→  {analysis.get('recommended_action', 'No action needed.')}{RESET}")

    print(f"\n{BOLD}{CYAN}{'═' * width}{RESET}\n")


# ── step 5 — save to log ──────────────────────────────────────────────────────

def save_to_log(analysis: dict, metrics: dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp":          datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "model":              MODEL,
        "metrics":            metrics,
        "what_is_happening":  analysis.get("what_is_happening", ""),
        "problems":           analysis.get("problems", []),
        "recommended_action": analysis.get("recommended_action", ""),
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry, indent=2))
        f.write("\n" + "─" * 60 + "\n")

    print(f"  {GREEN}✓{RESET} Report saved → {LOG_FILE}")


# ── main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    print(f"\n{BOLD}AI VPS Health Summary  (Cerebras · {MODEL}){RESET}")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # 1. API key
    try:
        api_key = load_api_key()
        print(f"  {GREEN}✓{RESET} Cerebras API key loaded")
    except EnvironmentError as exc:
        print(f"\n{RED}Error: {exc}{RESET}")
        sys.exit(1)

    # 2. Health report
    print(f"  Running health_check.py ...", end=" ", flush=True)
    try:
        health_report = run_health_check()
        lines = health_report.count("\n") + 1
        print(f"{GREEN}done{RESET} ({lines} lines)")
    except FileNotFoundError as exc:
        print(f"\n{RED}Error: {exc}{RESET}")
        sys.exit(1)
    except subprocess.TimeoutExpired:
        print(f"\n{RED}Error: health_check.py timed out.{RESET}")
        sys.exit(1)
    except ValueError as exc:
        print(f"\n{RED}Error: {exc}{RESET}")
        sys.exit(1)

    # 2b. Parse metrics for the snapshot panel
    metrics = parse_metrics(health_report)

    # 3. Cerebras inference
    print(f"  Calling Cerebras API ...", end=" ", flush=True)
    try:
        analysis = get_ai_summary(health_report, api_key)
        print(f"{GREEN}done{RESET}")
    except Exception as exc:
        msg = str(exc)
        if "401" in msg or "auth" in msg.lower() or "api_key" in msg.lower():
            print(f"\n{RED}Error: Invalid API key. Check CEREBRAS_API_KEY in .env{RESET}")
        elif "429" in msg or "rate" in msg.lower():
            print(f"\n{RED}Error: Rate limit hit. Wait a moment and retry.{RESET}")
        elif "connect" in msg.lower() or "network" in msg.lower():
            print(f"\n{RED}Error: Cannot reach Cerebras API. Check network.{RESET}")
        elif isinstance(exc, (json.JSONDecodeError, ValueError)):
            print(f"\n{RED}Error: Unexpected response format — {exc}{RESET}")
        else:
            print(f"\n{RED}Error: {exc}{RESET}")
        sys.exit(1)

    # 4 & 5. Display and persist
    print_summary(analysis, metrics)
    save_to_log(analysis, metrics)


if __name__ == "__main__":
    main()
