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
    Settings = [pscustomobject]@{ Enabled = $true; RestartCount = 0; RestartInterval = $null; StartWhenAvailable = $true; ExecutionTimeLimit = 'PT0S'; MultipleInstances = 'IgnoreNew' }
}

function Get-ScheduledTask($TaskName, $TaskPath) {
    if ($TaskName -ne 'Tradegazing-FleetDesk-Collector' -or $TaskPath -ne '\') { throw 'Unexpected lookup target' }
    $script:definition
}
function Set-ScheduledTask($TaskName, $TaskPath, $Settings) {
    if ($TaskName -ne 'Tradegazing-FleetDesk-Collector' -or $TaskPath -ne '\') { throw 'Unexpected update target' }
    if (-not $Settings.StartWhenAvailable -or $Settings.RestartCount -ne 3 -or $Settings.RestartInterval -ne 'PT1M' -or
        $Settings.ExecutionTimeLimit -ne 'PT0S' -or $Settings.MultipleInstances -ne 'IgnoreNew') {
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

function Assert-Rejected($object, $property, $replacement) {
    $old = $object.$property
    $blocked = $false
    try {
        $object.$property = $replacement
        try { . $target } catch { $blocked = $true }
        if (-not $blocked -or $script:changes -ne 1) { throw "Task guard failed for $property" }
    } finally { $object.$property = $old }
}
Assert-Rejected $script:definition.Settings 'Enabled' $false
Assert-Rejected $script:definition.Principal 'UserId' 'S-1-5-20'
Assert-Rejected $script:definition.Principal 'LogonType' 'Password'
Assert-Rejected $script:definition 'Actions' @($script:definition.Actions[0], $script:definition.Actions[0])
Assert-Rejected $script:definition.Actions[0] 'Execute' 'C:\Windows\System32\notepad.exe'
Assert-Rejected $script:definition.Actions[0] 'Arguments' '/d /c C:\FleetDesk\app\run-reader.cmd'
Assert-Rejected $script:definition.Actions[0] 'WorkingDirectory' 'C:\Other'
'Task update tests passed with mocked ScheduledTasks cmdlets.'
