# Register (or update) the Windows scheduled task that runs deploy/sync-model.ps1
# at logon and every 30 minutes, for the current user only. Run once:
#   powershell -ExecutionPolicy Bypass -File deploy\register-sync-model.ps1
# Remove it:  Unregister-ScheduledTask -TaskName 'jobsearch-sync-model' -Confirm:$false

$script = Join-Path $PSScriptRoot 'sync-model.ps1' | Resolve-Path
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$atLogon = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$every30 = New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Minutes 30)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName 'jobsearch-sync-model' -Force `
    -Description 'Pushes models\classifier.joblib to the home server (homelab) when it changed. See deploy/sync-model.ps1.' `
    -Action $action -Trigger @($atLogon, $every30) -Settings $settings | Out-Null
Write-Output "Task 'jobsearch-sync-model' registered: at logon + every 30 min. Log: $env:LOCALAPPDATA\jobsearch\sync-model.log"
