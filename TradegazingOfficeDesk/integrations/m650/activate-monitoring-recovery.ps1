[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = 'C:\FleetDesk'
$collector = 'Tradegazing-FleetDesk-Collector'
$reader = 'Tradegazing-FleetDesk-Reader'
$taskPath = '\'
$names = @('__main__.py', 'collector.py', 'retention.py', 'projection.py', 'run-collector.cmd')
$app = Join-Path $root 'app\fleet_desk'
$rollback = Join-Path $PSScriptRoot 'rollback'
$python = Join-Path $root 'python\python.exe'
$config = Join-Path $root 'private\collector.json'

function Installed-Path($name) {
    if ($name -eq 'run-collector.cmd') { return (Join-Path $root 'app\run-collector.cmd') }
    Join-Path $app $name
}

function Read-Task($name, $userId, $wrapper) {
    $t = Get-ScheduledTask -TaskName $name -TaskPath $taskPath
    $a = $t.Actions[0]
    if ($t.Actions.Count -ne 1 -or $a.Execute -ne "$env:SystemRoot\System32\cmd.exe" -or
        $a.WorkingDirectory -ne "$root\app" -or $a.Arguments -ne "/d /c $root\app\$wrapper" -or
        $t.Principal.UserId -notin $userId -or $t.Principal.LogonType -ne 'ServiceAccount' -or
        -not $t.Settings.Enabled -or $t.State -notin @('Running', 'Ready')) {
        throw "Unexpected scheduled task definition or state for $name"
    }
    $t
}

function Stop-MonitoringTask($name) {
    $t = Get-ScheduledTask -TaskName $name -TaskPath $taskPath
    if ($t.State -eq 'Running') { Stop-ScheduledTask -InputObject $t }
    $limit = [DateTime]::UtcNow.AddSeconds(15)
    do {
        $t = Get-ScheduledTask -TaskName $name -TaskPath $taskPath
        if ($t.State -eq 'Ready') { return }
        Start-Sleep -Milliseconds 200
    } while ([DateTime]::UtcNow -lt $limit)
    throw "Scheduled task did not stop: $name"
}

$originalCollector = Read-Task $collector @('LOCAL SERVICE', 'NT AUTHORITY\LOCAL SERVICE', 'S-1-5-19') 'run-collector.cmd'
$originalReader = Read-Task $reader @('NETWORK SERVICE', 'NT AUTHORITY\NETWORK SERVICE', 'S-1-5-20') 'run-reader.cmd'
if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or -not (Test-Path -LiteralPath $config -PathType Leaf)) {
    throw 'Could not resolve the installed Collector interpreter and configuration.'
}
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw | ConvertFrom-Json
$originalBytes = @{}
$replacementBytes = @{}
$sha = [Security.Cryptography.SHA256]::Create()
try {
    foreach ($name in $names) {
        $file = Installed-Path $name
        $originalBytes[$name] = [IO.File]::ReadAllBytes($file)
        $normalized = [Text.Encoding]::UTF8.GetString($originalBytes[$name]).Replace("`r`n", "`n")
        $hash = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($normalized))).Replace('-', '')
        if ($hash -ne $manifest.baseline.$name) { throw "Installed source diverges from patch base: $name" }
        $replacementBytes[$name] = [IO.File]::ReadAllBytes((Join-Path $PSScriptRoot $name))
        $hash = [BitConverter]::ToString($sha.ComputeHash($replacementBytes[$name])).Replace('-', '')
        if ($hash -ne $manifest.patched.$name) { throw "Staged source does not match deployment package: $name" }
    }
} finally { $sha.Dispose() }

New-Item -Path $rollback -ItemType Directory | Out-Null
foreach ($name in $names) { [IO.File]::WriteAllBytes((Join-Path $rollback $name), $originalBytes[$name]) }
Export-ScheduledTask -TaskName $collector -TaskPath $taskPath |
    Set-Content -LiteralPath (Join-Path $rollback 'collector-task.xml') -Encoding Unicode

$sourcesChanged = $false
$policyChanged = $false
try {
    Stop-MonitoringTask $reader
    Stop-MonitoringTask $collector
    $sourcesChanged = $true
    foreach ($name in $names) { [IO.File]::WriteAllBytes((Installed-Path $name), $replacementBytes[$name]) }
    $policyChanged = $true
    $policy = & (Join-Path $PSScriptRoot 'enable-collector-recovery.ps1')
    Start-ScheduledTask -TaskName $collector -TaskPath $taskPath
    & $python (Join-Path $PSScriptRoot 'await-indexes.py')
    if ($LASTEXITCODE -ne 0) { throw 'Collector SQLite startup migration did not complete' }
    if ((Get-ScheduledTask -TaskName $collector -TaskPath $taskPath).State -ne 'Running') {
        throw 'Collector stopped during startup'
    }
    Start-ScheduledTask -TaskName $reader -TaskPath $taskPath
    [pscustomobject]@{ status = 'ACTIVATED'; commit = $manifest.commit; indexes = 3; policy = $policy;
        rollback = $rollback; readerStartUtc = [DateTime]::UtcNow.ToString('o') } | ConvertTo-Json -Compress
} catch {
    $failure = $_
    if ($sourcesChanged) {
        Stop-MonitoringTask $reader
        Stop-MonitoringTask $collector
        foreach ($name in $names) { [IO.File]::WriteAllBytes((Installed-Path $name), $originalBytes[$name]) }
    }
    if ($policyChanged) {
        Set-ScheduledTask -TaskName $collector -TaskPath $taskPath -Settings $originalCollector.Settings | Out-Null
    }
    foreach ($old in @($originalCollector, $originalReader)) {
        if ($old.State -eq 'Running' -and (Get-ScheduledTask -TaskName $old.TaskName -TaskPath $taskPath).State -eq 'Ready') {
            Start-ScheduledTask -TaskName $old.TaskName -TaskPath $taskPath
        }
    }
    throw $failure
}
