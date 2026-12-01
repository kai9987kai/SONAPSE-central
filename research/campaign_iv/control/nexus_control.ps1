# NEXUS research worker control (no administrator rights needed).
#   nexus_control.ps1 start | status | pause | resume | stop | enable-autostart | disable-autostart
# start  : starts the existing `nexus worker run` only if no live worker exists (single instance), logs a restart event.
#          The worker itself enforces PAUSE_REQUESTED, STOP_WORKER, the 8 h/day ledger and the 15 GiB disk floor, and on
#          start returns interrupted RUNNING experiments to QUEUED (completed experiments are never re-run).
# pause  : creates data\PAUSE_REQUESTED (the current job finishes; no new job starts).  resume: removes it.
# stop   : creates data\STOP_WORKER (graceful: the worker exits after the current job) and disables nothing else.
# enable-autostart / disable-autostart : per-user scheduled task "NEXUS Research Worker" at logon, running `start`.
param([Parameter(Mandatory = $true)][ValidateSet("start", "status", "pause", "resume", "stop", "enable-autostart", "disable-autostart")][string]$Action)
$Root = "C:\Users\kai99\Desktop\kjk"
$Data = Join-Path $Root "data"
$Log = Join-Path $Data "worker_restarts.jsonl"
$TaskName = "NEXUS Research Worker"

function Get-LiveWorker {
    Get-CimInstance Win32_Process -Filter "name='python.exe' or name='nexus.exe'" |
        Where-Object { $_.CommandLine -match "nexus(\.exe)?`"?\s+worker\s+run" }
}
function Write-Event($kind, $detail) {
    $o = [ordered]@{ time = (Get-Date).ToString("o"); event = $kind; detail = $detail; user = $env:USERNAME }
    ($o | ConvertTo-Json -Compress) | Out-File -Append -Encoding utf8 $Log
}

switch ($Action) {
    "start" {
        $live = @(Get-LiveWorker)
        if ($live.Count -gt 0) { Write-Event "start_skipped_duplicate" ("pids " + ($live.ProcessId -join ",")); "Worker already running (pid $($live.ProcessId -join ','))"; break }
        if (Test-Path (Join-Path $Data "STOP_WORKER")) { Write-Event "start_skipped_stop_flag" "STOP_WORKER present"; "STOP_WORKER flag present: not starting (run 'resume' then 'start')"; break }
        $p = Start-Process -WindowStyle Hidden -FilePath "nexus" -ArgumentList "worker", "run" -WorkingDirectory $Root `
            -RedirectStandardOutput (Join-Path $Data "worker_stdout.log") -RedirectStandardError (Join-Path $Data "worker_stderr.log") -PassThru
        Write-Event "started" ("pid " + $p.Id); "Worker started (pid $($p.Id))"
    }
    "status" { Set-Location $Root; nexus worker status; "Live worker processes: " + (@(Get-LiveWorker).ProcessId -join ",") }
    "pause" { "pause requested" | Out-File -Encoding utf8 (Join-Path $Data "PAUSE_REQUESTED"); Write-Event "pause" ""; "Paused: current job finishes, no new job starts." }
    "resume" {
        Remove-Item -ErrorAction SilentlyContinue (Join-Path $Data "PAUSE_REQUESTED"), (Join-Path $Data "STOP_WORKER")
        Write-Event "resume" ""; "Resumed (pause/stop flags cleared). Run 'start' if no worker is running."
    }
    "stop" { "stop requested" | Out-File -Encoding utf8 (Join-Path $Data "STOP_WORKER"); Write-Event "stop" ""; "Graceful stop requested: worker exits after the current job." }
    "enable-autostart" {
        $act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`" start"
        $trg = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
        $set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
        $trg.Delay = "PT2M"
        Register-ScheduledTask -TaskName $TaskName -Action $act -Trigger $trg -Settings $set -Description "Starts the NEXUS research worker at logon (single instance; honours pause/stop/budget/disk floor)." -Force | Out-Null
        Write-Event "autostart_enabled" $TaskName; "Autostart enabled: '$TaskName' runs 2 min after logon."
    }
    "disable-autostart" {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
        Write-Event "autostart_disabled" $TaskName; "Autostart disabled and task removed."
    }
}
