#!/bin/sh
# Install a new model on the server, safely. Called by deploy/sync-model.ps1 (Fares's PC) after it uploaded
# models/classifier.joblib.new:   sh ~/jobsearch/deploy/install-model.sh <sha256 of the file on the PC>
#
# 1. the uploaded file must have the expected hash (a cut upload is refused);
# 2. the model is TESTED in the jobsearch image (same libraries as the portal): load + one prediction;
# 3. only then it replaces classifier.joblib (the old one is kept as classifier.joblib.prev);
# 4. a quick pipeline run re-classifies every offer with it right away.
# Any failure leaves the current model untouched. Log: ~/jobsearch/data/logs/model-install.log
set -eu
cd "$(dirname "$0")/.."
NEW=models/classifier.joblib.new
LOG=data/logs/model-install.log
mkdir -p data/logs
log() { echo "$(TZ=Africa/Tunis date '+%Y-%m-%dT%H:%M:%S') $*" | tee -a "$LOG"; }

expected="${1:-}"
[ -f "$NEW" ] || { log "ERROR: $NEW not found"; exit 1; }
actual=$(sha256sum "$NEW" | cut -d' ' -f1)
if [ "$actual" != "$expected" ]; then
  log "ERROR: hash mismatch (upload incomplete?) expected=$expected got=$actual — refused"
  rm -f "$NEW"; exit 1
fi

# Test in the image, isolated: no network, read-only, limited memory/CPU, low priority
if ! version=$(docker run --rm --network none --memory 600m --cpus 0.5 --cpu-shares 256 \
      -v "$PWD/models:/m:ro" jobsearch:local python -c "
import joblib
m = joblib.load('/m/classifier.joblib.new')
proba = m.predict_proba(['comptable confirme bilan fiscalite'])[0]
assert abs(sum(proba) - 1) < 1e-6 and len(m.classes_) >= 2
print(getattr(m, 'model_info_', {}).get('model_version', 'unknown'))
" 2>>"$LOG"); then
  log "ERROR: the new model does not load or predict in the portal image — refused, current model kept"
  rm -f "$NEW"; exit 1
fi

[ -f models/classifier.joblib ] && cp -p models/classifier.joblib models/classifier.joblib.prev
mv "$NEW" models/classifier.joblib      # atomic: the pipeline never sees half a file
log "installed model $version (sha256 ${actual%"${actual#????????????}"}…), previous kept as classifier.joblib.prev"

# Re-classify now (quick run: list pages only for known offers; the pipeline lock avoids overlapping runs)
docker compose -f deploy/compose.yaml exec -T -d scheduler python -m src.pipeline --quick \
  && log "quick run started: every offer will be re-classified with $version" \
  || log "WARNING: could not start the quick run; the next scheduled run will re-classify"
