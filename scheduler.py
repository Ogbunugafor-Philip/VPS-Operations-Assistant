#!/usr/bin/env python3
"""
VPS Health Monitor Scheduler
Runs health_check.py + ai_summary.py every 30 minutes as a background daemon.

Usage:
  python3 scheduler.py start       — start background daemon
  python3 scheduler.py stop        — stop the daemon
  python3 scheduler.py status      — check if running + next run time
  python3 scheduler.py run-once    — run one cycle in the foreground
  python3 scheduler.py foreground  — run scheduler in foreground (no fork)
"""

import subprocess
import sys
import os
import signal
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path


# ── auto-install ──────────────────────────────────────────────────────────────

def install_packages() -> None:
    try:
        import apscheduler  # noqa: F401
    except ImportError:
        print("  Installing APScheduler...", end=" ", flush=True)
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "apscheduler", "-q",
             "--break-system-packages", "--ignore-installed"],
        )
        print("done")

install_packages()

from apscheduler.schedulers.blocking import BlockingScheduler  # noqa: E402


# ── config ────────────────────────────────────────────────────────────────────

SCRIPT_DIR    = Path(__file__).parent
LOGS_DIR      = SCRIPT_DIR / "logs"
LOG_FILE      = LOGS_DIR / "scheduler.log"
PID_FILE      = SCRIPT_DIR / "scheduler.pid"
HEALTH_SCRIPT = SCRIPT_DIR / "health_check.py"
AI_SCRIPT     = SCRIPT_DIR / "ai_summary.py"
INTERVAL_MIN  = 30

RESET  = "\033[0m"
BOLD   = "\033[1m"
RED    = "\033[31m"
YELLOW = "\033[33m"
GREEN  = "\033[32m"
CYAN   = "\033[36m"


# ── logging setup ─────────────────────────────────────────────────────────────

def setup_logging(to_stdout: bool = True) -> logging.Logger:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    handlers = [logging.FileHandler(LOG_FILE, encoding="utf-8")]
    if to_stdout:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
        force=True,
    )
    return logging.getLogger("scheduler")


# ── pipeline ──────────────────────────────────────────────────────────────────

def run_pipeline() -> bool:
    """Run health_check.py then ai_summary.py in sequence.
    Returns True if both scripts succeed."""
    log = logging.getLogger("scheduler")
    run_id  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results = {}

    print(f"\n{BOLD}{CYAN}{'═' * 62}{RESET}")
    print(f"{BOLD}  Pipeline Cycle  ·  {run_id}{RESET}")
    print(f"{BOLD}{CYAN}{'═' * 62}{RESET}")

    for label, script in [
        ("health_check", HEALTH_SCRIPT),
        ("ai_summary",   AI_SCRIPT),
    ]:
        if not script.exists():
            msg = f"{script.name} not found at {script}"
            print(f"\n  {RED}✗  {msg}{RESET}")
            log.error(msg)
            results[label] = "NOT FOUND"
            continue

        print(f"\n{BOLD}  ▶  {script.name}{RESET}")
        print(f"  {'─' * 56}")

        try:
            proc = subprocess.run(
                [sys.executable, str(script)],
                text=True,
                timeout=120,
            )
            if proc.returncode == 0:
                results[label] = "SUCCESS"
            else:
                results[label] = f"FAILED (exit {proc.returncode})"
                print(f"\n  {RED}Exit code: {proc.returncode}{RESET}")
        except subprocess.TimeoutExpired:
            results[label] = "TIMED OUT"
            print(f"\n  {RED}✗  {script.name} timed out after 120s{RESET}")
        except Exception as exc:
            results[label] = f"ERROR: {exc}"
            print(f"\n  {RED}✗  {exc}{RESET}")

    # ── cycle summary ──────────────────────────────────────────────────────────
    overall = "SUCCESS" if all(v == "SUCCESS" for v in results.values()) else "PARTIAL/FAILED"
    color   = GREEN if overall == "SUCCESS" else RED

    print(f"\n{BOLD}{CYAN}{'─' * 62}{RESET}")
    print(f"  {BOLD}Cycle result:{RESET}  {color}{overall}{RESET}")
    for k, v in results.items():
        icon = f"{GREEN}✓{RESET}" if v == "SUCCESS" else f"{RED}✗{RESET}"
        print(f"    {icon}  {k}: {v}")
    print(f"{BOLD}{CYAN}{'═' * 62}{RESET}")

    log.info(
        "Cycle complete | "
        f"health_check={results.get('health_check','?')} | "
        f"ai_summary={results.get('ai_summary','?')} | "
        f"overall={overall}"
    )
    return overall == "SUCCESS"


# ── PID helpers ───────────────────────────────────────────────────────────────

def write_pid(pid: int) -> None:
    PID_FILE.write_text(str(pid))

def read_pid() -> int | None:
    if PID_FILE.exists():
        try:
            return int(PID_FILE.read_text().strip())
        except ValueError:
            pass
    return None

def is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


# ── commands ──────────────────────────────────────────────────────────────────

def cmd_start() -> None:
    pid = read_pid()
    if pid and is_running(pid):
        print(f"{YELLOW}Scheduler already running (PID {pid}){RESET}")
        return

    # Spawn scheduler.py foreground as a detached subprocess
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "foreground"],
        stdout=open(LOG_FILE, "a"),
        stderr=open(LOG_FILE, "a"),
        stdin=subprocess.DEVNULL,
        start_new_session=True,   # detach from parent's session
    )
    write_pid(proc.pid)

    # Brief pause so the daemon can write its first log line
    time.sleep(1)
    if is_running(proc.pid):
        print(f"{GREEN}{BOLD}Scheduler started in background{RESET}")
        print(f"  PID      : {proc.pid}")
        print(f"  Interval : every {INTERVAL_MIN} minutes")
        print(f"  Log      : {LOG_FILE}")
        print(f"\n  Useful commands:")
        print(f"    python3 scheduler.py status          — check status")
        print(f"    python3 scheduler.py stop            — stop the scheduler")
        print(f"    tail -f {LOG_FILE}   — follow live log")
    else:
        print(f"{RED}Scheduler failed to start — check {LOG_FILE}{RESET}")
        PID_FILE.unlink(missing_ok=True)


def cmd_stop() -> None:
    pid = read_pid()
    if pid and is_running(pid):
        os.kill(pid, signal.SIGTERM)
        time.sleep(0.5)
        PID_FILE.unlink(missing_ok=True)
        print(f"{GREEN}Scheduler stopped (was PID {pid}){RESET}")
    else:
        print(f"{YELLOW}Scheduler is not running{RESET}")
        PID_FILE.unlink(missing_ok=True)


def cmd_status() -> None:
    pid = read_pid()
    if pid and is_running(pid):
        print(f"{GREEN}{BOLD}Scheduler is running{RESET}  (PID {pid})")
        print(f"  Interval : every {INTERVAL_MIN} minutes")
        print(f"  Log      : {LOG_FILE}")
        # Show last few log entries
        if LOG_FILE.exists():
            lines = LOG_FILE.read_text().splitlines()
            recent = [l for l in lines if "[INFO]" in l][-5:]
            if recent:
                print(f"\n  Recent log entries:")
                for line in recent:
                    print(f"    {line}")
    else:
        print(f"{YELLOW}Scheduler is not running{RESET}")
        PID_FILE.unlink(missing_ok=True)


def cmd_foreground() -> None:
    """Run the scheduler in the foreground (used by the daemon subprocess)."""
    log = setup_logging(to_stdout=True)
    log.info(f"Scheduler started (PID {os.getpid()}) — interval: {INTERVAL_MIN} min")

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        run_pipeline,
        trigger="interval",
        minutes=INTERVAL_MIN,
        id="health_pipeline",
        name="VPS Health Pipeline",
        misfire_grace_time=120,
        coalesce=True,
    )

    # Run first cycle immediately, then let APScheduler handle the rest
    run_pipeline()

    nxt = datetime.now(tz=timezone.utc) + timedelta(minutes=INTERVAL_MIN)
    nxt_str = nxt.strftime("%Y-%m-%d %H:%M:%S UTC")
    log.info(f"Next run scheduled at: {nxt_str}")
    print(f"\n  {BOLD}Next run:{RESET} {nxt_str}")
    print(f"  (every {INTERVAL_MIN} minutes)\n")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Scheduler stopped by signal.")
        PID_FILE.unlink(missing_ok=True)


def cmd_run_once() -> None:
    """Run one pipeline cycle in the foreground and exit."""
    setup_logging(to_stdout=True)
    success = run_pipeline()
    sys.exit(0 if success else 1)


# ── entry point ───────────────────────────────────────────────────────────────

COMMANDS = {
    "start":      cmd_start,
    "stop":       cmd_stop,
    "status":     cmd_status,
    "foreground": cmd_foreground,
    "run-once":   cmd_run_once,
}

def main() -> None:
    default_cmd = "foreground" if os.getenv("AGENTIC_VPS_DOCKER") == "1" else "start"
    cmd = sys.argv[1] if len(sys.argv) > 1 else default_cmd
    if cmd not in COMMANDS:
        print(f"Usage: python3 scheduler.py [{' | '.join(COMMANDS)}]")
        sys.exit(1)
    COMMANDS[cmd]()


if __name__ == "__main__":
    main()
