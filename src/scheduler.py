"""Auto-refresh: runs the pipeline at fixed times, forever. Owner: Person A (Fares).

    03:00                 full run   (every field updated, ~1 h 45)
    09:00, 15:00, 21:00   full run, or quick run with --quick-runs (detail pages only for new offers)

Times are Tunis time. Each run is a NEW Python process (`python -m src.pipeline …`), so:
  - the latest model saved by B is loaded at every run (no restart needed);
  - if a run crashes, the scheduler itself keeps going.

Usage: python -m src.scheduler
"""
from __future__ import annotations

import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from src.scraping.common import log

ROOT = Path(__file__).resolve().parents[1]
TIMEZONE = "Africa/Tunis"
FULL_RUN_HOURS = "3"            # nightly full run
REFRESH_HOURS = "9,15,21"       # the other runs of the day (6 h apart)
RUN_TIMEOUT = 4 * 3600          # a run taking longer than 4 h is stopped

PIPELINE_EXIT = {0: "OK", 1: "a site failed", 2: "another run was in progress"}


def run_pipeline(*args: str, timeout: float = RUN_TIMEOUT) -> int:
    """Run `python -m src.pipeline <args>` in a new process and return its exit code.

    The pipeline writes its own detailed log (data/logs/pipeline.log); here we only log start and end.
    """
    cmd = [sys.executable, "-m", "src.pipeline", *args]
    log(f"scheduler: start  {' '.join(cmd[1:])}")
    started = time.monotonic()
    try:
        code = subprocess.run(cmd, cwd=ROOT, timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        log(f"scheduler: run stopped after {timeout / 3600:.1f} h (timeout)")
        return -1
    minutes = (time.monotonic() - started) / 60
    log(f"scheduler: end    exit code {code} ({PIPELINE_EXIT.get(code, 'crash')}), {minutes:.1f} min")
    return code


def build_scheduler() -> BlockingScheduler:
    """The scheduler with its two jobs (not started)."""
    scheduler = BlockingScheduler(
        timezone=TIMEZONE,
        job_defaults={
            "max_instances": 1,          # never two runs of the same job at once
            "coalesce": True,            # several missed times (server off) -> run once, not N times
            "misfire_grace_time": 3600,  # restarted at 03:20 -> the 03:00 run still happens
        },
    )
    scheduler.add_job(run_pipeline, CronTrigger(hour=FULL_RUN_HOURS, minute=0, timezone=TIMEZONE),
                      id="full", name="full run")
    scheduler.add_job(run_pipeline, CronTrigger(hour=REFRESH_HOURS, minute=0, timezone=TIMEZONE),
                      id="refresh", name="refresh run")
    return scheduler


def main() -> None:
    scheduler = build_scheduler()
    for job in scheduler.get_jobs():
        log(f"scheduler: {job.name}: next at {job.trigger.get_next_fire_time(None, datetime.now(ZoneInfo(TIMEZONE))):%Y-%m-%d %H:%M}")
    try:
        scheduler.start()  # blocks forever
    except (KeyboardInterrupt, SystemExit):
        log("scheduler: stopped")


if __name__ == "__main__":
    main()
