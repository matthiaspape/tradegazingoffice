# Run with PowerShell. ScheduledTasks cmdlets are mocked.
$ErrorActionPreference = 'Stop'
$env:SystemRoot = 'C:\Windows'
$target = Join-Path $PSScriptRoot 'enable-collector-recovery.ps1'
$script:changes = 0
$script:definition = [pscustomobject]@{
    Actions = @([pscustomobject]@{
        Execute = 'C:\Windows\System32\cmd.exe'
        Arguments = '/d /c C:\FleetDesk\app\run-collector.cmd'
        WorkingDirectory = 'C:\FleetDesk\app'
    })
    Principal = [pscustomobject]@{ UserId = 'LOCAL SERVICE'; LogonType = 'ServiceAccount' }
    Settings = [pscustomobject]@{ Enabled = $true; RestartCount = 0; RestartInterval = $null; StartWhenAvailable = $true }
}

function Get-ScheduledTask($TaskName, $TaskPath) {
    if ($TaskName -ne 'Tradegazing-FleetDesk-Collector' -or $TaskPath -ne '\') { throw 'Unexpected lookup target' }
    $script:definition
}
function Set-ScheduledTask($TaskName, $TaskPath, $Settings) {
    if ($TaskName -ne 'Tradegazing-FleetDesk-Collector' -or $TaskPath -ne '\') { throw 'Unexpected update target' }
    if (-not $Settings.StartWhenAvailable -or $Settings.RestartCount -ne 3 -or $Settings.RestartInterval -ne 'PT1M') {
        throw 'Unexpected task settings'
    }
    $script:changes++
}
function Start-ScheduledTask { throw 'The script must not start the task' }

$first = . $target
$again = . $target
if ($script:changes -ne 1 -or $first.restartCount -ne 3 -or $again.restartInterval -ne 'PT1M') {
    throw 'Task update is not idempotent'
}

$script:definition.Settings.Enabled = $false
$disabledBlocked = $false
try { . $target } catch { $disabledBlocked = $true }
if (-not $disabledBlocked -or $script:changes -ne 1) { throw 'Disabled task was not preserved' }

$script:definition.Settings.Enabled = $true
$script:definition.Actions[0].Arguments = '/d /c C:\FleetDesk\app\run-reader.cmd'
$foreignBlocked = $false
try { . $target } catch { $foreignBlocked = $true }
if (-not $foreignBlocked -or $script:changes -ne 1) { throw 'Foreign task was not preserved' }
'Task update tests passed with mocked ScheduledTasks cmdlets.'
