# Push Idriss's model from Fares's PC to the home server when it changed.
# Run by the Windows Task Scheduler at logon and every 30 minutes (deploy/register-sync-model.ps1).
#
#   local : <repo>\models\classifier.joblib   (where Fares puts the file Idriss sends)
#   server: ~/jobsearch/models/classifier.joblib
# Different SHA-256 -> upload as classifier.joblib.new -> deploy/install-model.sh tests it and installs it.
# Server off / PC offline: nothing happens, the next run retries. Log: %LOCALAPPDATA%\jobsearch\sync-model.log

$ErrorActionPreference = 'Stop'
$Server = 'fares@tandhim'
$Local = Join-Path $PSScriptRoot '..\models\classifier.joblib' | Resolve-Path -ErrorAction SilentlyContinue
$LogDir = Join-Path $env:LOCALAPPDATA 'jobsearch'
$Log = Join-Path $LogDir 'sync-model.log'
New-Item -ItemType Directory -Force $LogDir | Out-Null

function Write-Log([string]$Message) {
    "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') $Message" | Add-Content -Path $Log -Encoding utf8
}

$ssh = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')

if (-not $Local) { exit 0 }                                  # no model on the PC: nothing to do
$item = Get-Item $Local
if (((Get-Date) - $item.LastWriteTime).TotalSeconds -lt 60) {
    Write-Log "model file changed less than 1 min ago (copy in progress?): next run"
    exit 0
}
$hash = (Get-FileHash -Algorithm SHA256 $item.FullName).Hash.ToLower()

$remote = & ssh @ssh $Server "sha256sum ~/jobsearch/models/classifier.joblib 2>/dev/null | cut -d' ' -f1"
if ($LASTEXITCODE -eq 255) { Write-Log "server unreachable: next run"; exit 0 }
if ($remote -eq $hash) { exit 0 }                            # same model: nothing to do (no log line)

Write-Log "new model on the PC (sha256 $($hash.Substring(0,12))..., server $("$remote".PadRight(12).Substring(0,12))...): uploading"
& scp -B -q -o ConnectTimeout=15 $item.FullName "${Server}:jobsearch/models/classifier.joblib.new"
if ($LASTEXITCODE -ne 0) { Write-Log "upload failed: next run"; exit 1 }

$out = & ssh @ssh $Server "sh ~/jobsearch/deploy/install-model.sh $hash" 2>&1
$out | ForEach-Object { Write-Log "server: $_" }
if ($LASTEXITCODE -ne 0) { Write-Log "install refused by the server (see above): current model kept"; exit 1 }
Write-Log "done"
