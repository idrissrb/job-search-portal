#!/bin/sh
# Housekeeping of the jobsearch project, run by cron every 15 minutes (server in UTC, decisions in Tunis time):
#   */15 * * * * /bin/sh /home/fares/jobsearch/deploy/cron.sh >/dev/null 2>&1
#
#   any time       : is there a new commit on GitHub main? daytime -> only noted ("update pending")
#   02:00-02:59    : nightly backup of the database (before the 03:00 full run), last 7 kept
#   05:00-06:59    : apply a pending update (build + restart) when no pipeline run is in progress;
#                    if the portal is not healthy afterwards, go back to the previous image
# Image builds are heavy for this small server: they only happen at night (see the Tandhim slowdown of
# 2026-11-30). `sh deploy/cron.sh --update-now` applies an update immediately.
# Log: ~/jobsearch/data/logs/cron.log. Touches only the jobsearch project.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=data/logs/cron.log
COMPOSE="docker compose -f deploy/compose.yaml"
mkdir -p data/logs data/backups
log() { echo "$(TZ=Africa/Tunis date '+%Y-%m-%dT%H:%M:%S') $*" >> "$LOG"; }

# one housekeeping at a time
exec 9>data/logs/.cron.lock
flock -n 9 || exit 0

hour=$(TZ=Africa/Tunis date +%H)
today=$(TZ=Africa/Tunis date +%Y%m%d)

# ---------------------------------------------------------------- backup (02:xx, once a day)
if [ "$hour" = "02" ] && [ ! -f "data/backups/jobs-$today.db.gz" ]; then
  if $COMPOSE exec -T scheduler python -c "
import sqlite3
src = sqlite3.connect('data/jobs.db')
dst = sqlite3.connect('data/backups/jobs-$today.db')
src.backup(dst)   # consistent copy, even while the portal reads
dst.close(); src.close()
" && gzip -f "data/backups/jobs-$today.db"; then
    ls -1t data/backups/jobs-*.db.gz | tail -n +8 | xargs -r rm -f      # keep the last 7
    log "backup: data/backups/jobs-$today.db.gz ($(du -h "data/backups/jobs-$today.db.gz" | cut -f1))"
  else
    rm -f "data/backups/jobs-$today.db"
    log "backup: FAILED"
  fi
fi

# ---------------------------------------------------------------- code updates
git fetch -q origin main 2>>"$LOG" || { log "update: git fetch failed"; exit 0; }
target=$(git rev-parse --short origin/main)
# up to date = the code is at origin/main AND the running image was built from it (a manual `git pull`, e.g. for
# deploy/serve.json, must not stop the image from being rebuilt with the new code)
built=$(cat data/logs/.image-commit 2>/dev/null)
if [ "$(git rev-parse --short HEAD)" = "$target" ] && [ "$built" = "$target" ]; then
  rm -f data/logs/.update-pending; exit 0
fi
# a commit that already failed (build or health) is not retried every night; a newer commit is
[ "$(cat data/logs/.update-failed 2>/dev/null)" = "$target" ] && exit 0
if [ "${1:-}" != "--update-now" ] && [ "$hour" != "05" ] && [ "$hour" != "06" ]; then
  # daytime: note it once, build tonight
  [ "$(cat data/logs/.update-pending 2>/dev/null)" = "$target" ] || { echo "$target" > data/logs/.update-pending; log "update: $target pending, applied between 05:00 and 07:00"; }
  exit 0
fi

# no update in the middle of a pipeline run (the scheduler would be recreated)
if ! flock -n data/pipeline.lock true 2>/dev/null; then
  log "update: a pipeline run is in progress, retry in 15 min"; exit 0
fi

previous=$(git rev-parse --short HEAD)
log "update: $previous -> $target (image built from ${built:-unknown})"
git merge -q --ff-only origin/main 2>>"$LOG" || { log "update: cannot fast-forward (local changes?), skipped"; exit 0; }
docker image tag jobsearch:local jobsearch:previous 2>/dev/null
if ! $COMPOSE build >>"$LOG" 2>&1; then
  log "update: build FAILED, the running version ($previous) stays online"
  git reset -q --hard "$previous"; echo "$target" > data/logs/.update-failed; exit 0
fi
$COMPOSE up -d >>"$LOG" 2>&1

# the portal must become healthy, otherwise roll back to the previous image
for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do
  sleep 10
  status=$(docker inspect --format '{{.State.Health.Status}}' jobsearch-portal-1 2>/dev/null)
  [ "$status" = "healthy" ] && { rm -f data/logs/.update-pending; echo "$target" > data/logs/.image-commit; log "update: $target online, portal healthy"; exit 0; }
done
log "update: portal NOT healthy after the update -> rolling back to $previous"
git reset -q --hard "$previous"
docker image tag jobsearch:previous jobsearch:local
$COMPOSE up -d >>"$LOG" 2>&1
echo "$target" > data/logs/.update-failed
log "update: rolled back to $previous (commit $target will not be retried; push a fix)"
