# Update the existing production Collector registration. Does not start the task.
$ErrorActionPreference = 'Stop'
$name = 'Tradegazing-FleetDesk-Collector'
$path = '\'
$task = Get-ScheduledTask -TaskName $name -TaskPath $path
if (@($task.Actions).Count -ne 1 -or -not $task.Actions) {
    throw 'Expected one FleetDesk Collector action. No task settings changed.'
}
$action = $task.Actions[0]
if (
    $action.Execute -ne "$env:SystemRoot\System32\cmd.exe" -or
    $action.Arguments -ne '/d /c C:\FleetDesk\app\run-collector.cmd' -or
    $action.WorkingDirectory -ne 'C:\FleetDesk\app' -or
    $task.Principal.UserId -notin @('LOCAL SERVICE', 'NT AUTHORITY\LOCAL SERVICE', 'S-1-5-19') -or
    $task.Principal.LogonType -ne 'ServiceAccount' -or -not $task.Settings.Enabled) {
    throw 'Expected the enabled FleetDesk Collector registration. No task settings changed.'
}

$settings = $task.Settings
if ($settings.RestartCount -ne 3 -or $settings.RestartInterval -ne 'PT1M') {
    $settings.RestartCount = 3
    $settings.RestartInterval = 'PT1M'
    Set-ScheduledTask -TaskName $name -TaskPath $path -Settings $settings | Out-Null
}

[pscustomobject]@{ task = $name; restartCount = 3; restartInterval = 'PT1M' }
