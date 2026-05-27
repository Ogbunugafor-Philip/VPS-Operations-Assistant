#!/usr/bin/env python3
"""VPS health check — reports CPU, RAM, disk, uptime, services, ports, and recent errors."""

import os
import shutil
import socket
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path


# ── helpers ──────────────────────────────────────────────────────────────────

RESET  = "\033[0m"
BOLD   = "\033[1m"
RED    = "\033[31m"
YELLOW = "\033[33m"
GREEN  = "\033[32m"
CYAN   = "\033[36m"


def header(title: str) -> None:
    width = 60
    print(f"\n{BOLD}{CYAN}{'─' * width}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'─' * width}{RESET}")


def status_color(value: float, warn: float, crit: float) -> str:
    if value >= crit:
        return RED
    if value >= warn:
        return YELLOW
    return GREEN


def run(cmd: str, timeout: int = 10) -> str:
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return "(timed out)"
    except Exception as exc:
        return f"(error: {exc})"


# ── sections ─────────────────────────────────────────────────────────────────

def cpu_usage() -> None:
    header("CPU Usage")
    try:
        # Read /proc/stat twice 0.5 s apart for an accurate idle delta
        def read_cpu():
            with open("/proc/stat") as f:
                line = f.readline()
            fields = list(map(int, line.split()[1:]))
            idle = fields[3]
            total = sum(fields)
            return idle, total

        idle1, total1 = read_cpu()
        time.sleep(0.5)
        idle2, total2 = read_cpu()

        delta_idle  = idle2  - idle1
        delta_total = total2 - total1
        usage = 100.0 * (1 - delta_idle / delta_total) if delta_total else 0.0
        color = status_color(usage, 70, 90)
        print(f"  CPU Usage : {color}{BOLD}{usage:.1f}%{RESET}")
    except Exception as exc:
        print(f"  (could not read CPU stats: {exc})")

    # Load averages
    with open("/proc/loadavg") as f:
        parts = f.read().split()
    print(f"  Load Avg  : {parts[0]} (1m)  {parts[1]} (5m)  {parts[2]} (15m)")

    # Core count
    cores = os.cpu_count() or 1
    print(f"  CPU Cores : {cores}")


def ram_usage() -> None:
    header("RAM Usage")
    try:
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                key, val = line.split(":", 1)
                info[key.strip()] = int(val.split()[0])  # kB

        total     = info["MemTotal"]
        available = info["MemAvailable"]
        used      = total - available
        pct       = 100.0 * used / total if total else 0.0

        def fmt(kb: int) -> str:
            return f"{kb / 1_048_576:.2f} GB"

        color = status_color(pct, 75, 90)
        print(f"  Total     : {fmt(total)}")
        print(f"  Used      : {color}{BOLD}{fmt(used)} ({pct:.1f}%){RESET}")
        print(f"  Available : {fmt(available)}")

        swap_total = info.get("SwapTotal", 0)
        swap_free  = info.get("SwapFree",  0)
        swap_used  = swap_total - swap_free
        if swap_total:
            spct  = 100.0 * swap_used / swap_total
            scolor = status_color(spct, 50, 80)
            print(f"  Swap      : {scolor}{fmt(swap_used)} / {fmt(swap_total)} ({spct:.1f}%){RESET}")
        else:
            print("  Swap      : not configured")
    except Exception as exc:
        print(f"  (could not read memory stats: {exc})")


def disk_usage() -> None:
    header("Disk Usage")
    try:
        total, used, free = shutil.disk_usage("/")
        gb = 1_073_741_824
        pct = 100.0 * used / total if total else 0.0
        color = status_color(pct, 80, 90)
        print(f"  Mount /")
        print(f"    Total : {total / gb:.1f} GB")
        print(f"    Used  : {color}{BOLD}{used / gb:.1f} GB ({pct:.1f}%){RESET}")
        print(f"    Free  : {free / gb:.1f} GB")
    except Exception as exc:
        print(f"  (could not read disk stats: {exc})")

    # Additional mount points from df
    df = run("df -h --output=target,size,used,avail,pcent 2>/dev/null | tail -n +2")
    skip = {"/", "/dev", "/sys", "/proc", "/run"}
    extras = []
    for line in df.splitlines():
        parts = line.split()
        if len(parts) == 5 and parts[0] not in skip and not parts[0].startswith("/sys") \
                and not parts[0].startswith("/proc") and not parts[0].startswith("/dev/"):
            extras.append(parts)
    if extras:
        print()
        for mount, size, used_h, avail, pct_str in extras:
            try:
                pct_val = float(pct_str.rstrip("%"))
                color = status_color(pct_val, 80, 90)
            except ValueError:
                color = RESET
            print(f"  Mount {mount}")
            print(f"    Total:{size}  Used:{color}{used_h} ({pct_str}){RESET}  Free:{avail}")


def system_uptime() -> None:
    header("System Uptime")
    try:
        with open("/proc/uptime") as f:
            secs = float(f.read().split()[0])
        td = timedelta(seconds=int(secs))
        days    = td.days
        hours   = td.seconds // 3600
        minutes = (td.seconds % 3600) // 60
        print(f"  Uptime    : {days}d {hours}h {minutes}m")
    except Exception as exc:
        print(f"  (could not read uptime: {exc})")

    boot = run("who -b 2>/dev/null | awk '{print $3, $4}'")
    if boot:
        print(f"  Boot Time : {boot}")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"  Checked At: {now}")
    print(f"  Hostname  : {socket.gethostname()}")


def _services_from_proc() -> list[str]:
    """Read service names from /proc by finding direct children of PID 1."""
    interpreters = {"python3", "python", "python2", "node", "nodejs", "ruby", "perl", "java", "gunicorn"}
    services: list[str] = []
    seen: set[str] = set()

    for pid_dir in sorted(Path("/proc").iterdir(),
                          key=lambda p: int(p.name) if p.name.isdigit() else 0):
        if not pid_dir.name.isdigit():
            continue
        try:
            raw = (pid_dir / "cmdline").read_bytes()
            if not raw:
                continue  # kernel thread

            status: dict[str, str] = {}
            for line in (pid_dir / "status").read_text(errors="replace").splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    status[k.strip()] = v.strip()

            if int(status.get("PPid", -1)) != 1:
                continue  # only direct children of systemd/init

            parts = [p for p in raw.decode("utf-8", errors="replace").split("\x00") if p]
            if not parts:
                continue

            # argv[0] may embed flags (sshd, nginx rewrite it) — use first token only.
            # Strip leading @ (dbus-daemon convention) and resolve to basename.
            # lstrip @ (dbus), rstrip : (sshd/nginx rewrite argv[0] as "sshd: ...")
            raw_exe = parts[0].split()[0].lstrip("@").rstrip(":")
            exe = Path(raw_exe).name

            if exe in interpreters:
                # For python3 -m module or python3 /path/script.py, skip flag args
                next_arg = next((p for p in parts[1:] if p and not p.startswith("-")), None)
                display = Path(next_arg).name if next_arg else exe
            else:
                display = exe

            # Drop entries that are purely punctuation / empty
            if not display or not any(c.isalnum() for c in display):
                continue

            if display not in seen:
                seen.add(display)
                services.append(display)
        except (PermissionError, FileNotFoundError, ValueError, OSError):
            continue

    return services


def running_services() -> None:
    in_docker = Path("/.dockerenv").exists()

    if not in_docker:
        header("Running Services (systemd active units)")
        out = run(
            "systemctl list-units --type=service --state=running "
            "--no-pager --no-legend 2>/dev/null"
        )
        if not out:
            print("  (systemctl not available or no running services)")
            return
        lines = out.splitlines()
        print(f"  {GREEN}{BOLD}{len(lines)} service(s) running{RESET}")
        for line in lines:
            name = line.split()[0]
            print(f"    {GREEN}●{RESET} {name}")
        return

    # Docker mode: systemd D-Bus unavailable, read from /proc instead
    header("Running Services (via /proc)")
    services = _services_from_proc()
    if services:
        print(f"  {GREEN}{BOLD}{len(services)} service(s) running{RESET}")
        for svc in services:
            print(f"    {GREEN}●{RESET} {svc}")
    else:
        print("  (no services found — ensure pid: host is set in docker-compose.yml)")


def open_ports() -> None:
    header("Open / Listening Ports")
    # prefer ss, fall back to netstat
    out = run("ss -tlnp 2>/dev/null")
    if not out or "command not found" in out:
        out = run("netstat -tlnp 2>/dev/null")

    if not out:
        print("  (could not retrieve port info — install iproute2 or net-tools)")
        return

    lines = [l for l in out.splitlines() if "LISTEN" in l]
    if not lines:
        print("  No listening TCP ports found.")
        return

    print(f"  {'Proto':<6} {'Local Address':<30} {'Process'}")
    print(f"  {'─'*5:<6} {'─'*29:<30} {'─'*20}")
    for line in lines:
        parts = line.split()
        if len(parts) >= 5:
            proto  = parts[0]
            local  = parts[4]
            proc   = parts[-1] if len(parts) > 5 else "—"
            print(f"  {proto:<6} {local:<30} {proc}")


def recent_errors() -> None:
    header("Recent Error Logs (journalctl, last 1 hour)")
    out = run(
        'journalctl -p err --since "1 hour ago" --no-pager -n 50 '
        '--output=short-iso 2>/dev/null'
    )
    if not out or "No entries" in out or "-- No entries --" in out:
        print(f"  {GREEN}No errors found in the last hour.{RESET}")
        return

    lines = out.splitlines()
    # strip journalctl header lines
    log_lines = [l for l in lines if not l.startswith("--")]
    if not log_lines:
        print(f"  {GREEN}No errors found in the last hour.{RESET}")
        return

    print(f"  {RED}{BOLD}{len(log_lines)} error(s) found:{RESET}")
    for line in log_lines:
        print(f"  {RED}{line}{RESET}")


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    print(f"\n{BOLD}VPS Health Check Report{RESET}")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    cpu_usage()
    ram_usage()
    disk_usage()
    system_uptime()
    running_services()
    open_ports()
    recent_errors()

    print(f"\n{BOLD}{CYAN}{'─' * 60}{RESET}")
    print(f"{BOLD}Health check complete.{RESET}\n")


if __name__ == "__main__":
    main()
