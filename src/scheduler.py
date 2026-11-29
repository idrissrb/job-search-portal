"""Auto-refresh: runs the pipeline at fixed times, forever. Owner: Person A (Fares).

    03:00                 full run   (every field updated, ~1 h 45)
    09:00, 15:00, 21:00   full run, or quick run with --quick-runs (detail pages only for new offers)

Times are Tunis time. Each run is a NEW Python process (`python -m src.pipeline …`), so:
  - the latest model saved by B is loaded at every run (no restart needed);
  - if a run crashes, the scheduler itself keeps going.

Usage:
    python -m src.scheduler                    # full runs at 03, 09, 15, 21
    python -m src.scheduler --quick-runs       # 03 full, 09/15/21 quick (once contract v3.1 is agreed)
    python -m src.scheduler --run-now          # also one run at start (empty DB on a new server)
"""
from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from src.scraping.common import LOG_DIR, log, log_to_file

ROOT = Path(__file__).resolve().parents[1]
TIMEZONE = "Africa/Tunis"
FULL_RUN_HOURS = "3"            # nightly full run
REFRESH_HOURS = "9,15,21"       # the other runs of the day (6 h apart)
RUN_TIMEOUT = 4 * 3600          # a run taking longer than 4 h is stopped

JOB_DEFAULTS = {
    "max_instances": 1,          # never two runs of the same job at once
    "coalesce": True,            # several missed times (server off) -> run once, not N times
    "misfire_grace_time": 3600,  # restarted at 03:20 -> the 03:00 run still happens
}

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
    meaning = PIPELINE_EXIT.get(code) or ("stopped from outside" if code < 0 or code >= 128 else "crash")
    log(f"scheduler: end    exit code {code} ({meaning}), {minutes:.1f} min")
    return code


def build_scheduler(quick_runs: bool = False, extra_args: tuple[str, ...] = (),
                    every_minutes: int | None = None) -> BlockingScheduler:
    """The scheduler with its two jobs (not started).

    quick_runs     : the 09/15/21 runs are quick runs (`--quick`) — only once contract v3.1 is agreed.
    extra_args     : appended to every pipeline command (testing, e.g. ("--sources", "keejob")).
    every_minutes  : testing — the refresh job runs every N minutes instead of 09/15/21.
    """
    scheduler = BlockingScheduler(
        timezone=TIMEZONE,
        job_defaults=JOB_DEFAULTS,
    )
    refresh_args = ("--quick",) if quick_runs else ()
    scheduler.add_job(run_pipeline, CronTrigger(hour=FULL_RUN_HOURS, minute=0, timezone=TIMEZONE),
                      args=extra_args, id="full", name="full run")
    refresh_trigger = (IntervalTrigger(minutes=every_minutes, timezone=TIMEZONE) if every_minutes
                       else CronTrigger(hour=REFRESH_HOURS, minute=0, timezone=TIMEZONE))
    scheduler.add_job(run_pipeline, refresh_trigger, args=refresh_args + extra_args, id="refresh",
                      name="quick run" if quick_runs else "refresh run (full)")
    return scheduler


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the pipeline automatically (Tunis time)")
    parser.add_argument("--quick-runs", action="store_true",
                        help="09/15/21 runs are quick runs (needs contract v3.1); default: full runs")
    parser.add_argument("--run-now", action="store_true", help="also run the pipeline once at start")
    parser.add_argument("--pipeline-args", default="",
                        help='extra pipeline arguments for every run (testing), e.g. "--sources keejob"')
    parser.add_argument("--every-minutes", type=int, help="testing: refresh run every N minutes")
    parser.add_argument("--log-file", type=Path, default=LOG_DIR / "scheduler.log")
    args = parser.parse_args(argv)

    log_to_file(args.log_file)
    extra = tuple(shlex.split(args.pipeline_args))
    scheduler = build_scheduler(args.quick_runs, extra, args.every_minutes)
    log(f"scheduler: started ({'quick' if args.quick_runs else 'full'} refresh runs"
        + (f", extra args: {' '.join(extra)}" if extra else "") + ")")
    if args.run_now:
        # a one-off job right away, same mode as the refresh runs (on an empty DB a quick run fetches
        # every detail page anyway: all offers are new); added to the scheduler so its rules still apply
        refresh_args = ("--quick",) if args.quick_runs else ()
        scheduler.add_job(run_pipeline, args=refresh_args + extra, id="now", name="run at start")
    now = datetime.now(ZoneInfo(TIMEZONE))
    for job in scheduler.get_jobs():
        next_time = job.trigger.get_next_fire_time(None, now)
        log(f"scheduler: {job.name}: next at {next_time:%Y-%m-%d %H:%M}")
    try:
        scheduler.start()  # blocks forever
    except (KeyboardInterrupt, SystemExit):
        log("scheduler: stopped")


if __name__ == "__main__":
    main()
