"""Scheduler tests: the planned times and the pipeline commands. No pipeline is really run."""
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from src import scheduler

TUNIS = ZoneInfo("Africa/Tunis")


def next_times(job, start, n):
    times, t = [], start
    for _ in range(n):
        t = job.trigger.get_next_fire_time(None, t)
        times.append(t.strftime("%d %H:%M"))
        t = t.replace(second=1)
    return times


def test_planned_times_tunis():
    s = scheduler.build_scheduler()
    jobs = {job.id: job for job in s.get_jobs()}
    start = datetime(2026, 11, 29, 18, 45, tzinfo=TUNIS)
    assert next_times(jobs["full"], start, 2) == ["30 03:00", "01 03:00"]
    assert next_times(jobs["refresh"], start, 4) == ["29 21:00", "30 09:00", "30 15:00", "30 21:00"]


def test_job_arguments():
    full_only = {job.id: job.args for job in scheduler.build_scheduler().get_jobs()}
    assert full_only == {"full": (), "refresh": ()}  # until contract v3.1: full runs only
    quick = {job.id: job.args for job in scheduler.build_scheduler(quick_runs=True).get_jobs()}
    assert quick == {"full": (), "refresh": ("--quick",)}
    test = {job.id: job.args for job in
            scheduler.build_scheduler(True, ("--sources", "keejob"), every_minutes=1).get_jobs()}
    assert test == {"full": ("--sources", "keejob"), "refresh": ("--quick", "--sources", "keejob")}


def test_safety_settings():
    # applied by APScheduler to every job when the scheduler starts
    assert scheduler.JOB_DEFAULTS == {"max_instances": 1, "coalesce": True, "misfire_grace_time": 3600}
    assert scheduler.build_scheduler()._job_defaults["misfire_grace_time"] == 3600


def test_run_pipeline_new_process(monkeypatch):
    calls = []

    def fake_run(cmd, cwd, timeout):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, returncode=1)

    monkeypatch.setattr(scheduler.subprocess, "run", fake_run)
    assert scheduler.run_pipeline("--quick") == 1
    assert calls == [[sys.executable, "-m", "src.pipeline", "--quick"]]


def test_run_pipeline_timeout(monkeypatch):
    def fake_run(cmd, cwd, timeout):
        raise subprocess.TimeoutExpired(cmd, timeout)

    monkeypatch.setattr(scheduler.subprocess, "run", fake_run)
    assert scheduler.run_pipeline(timeout=1) == -1
