$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$recordPath=Join-Path $projectRoot '.local\processes.json'
if (-not (Test-Path -LiteralPath $recordPath)) { Write-Host 'No launcher-owned processes recorded.'; exit }
$records=Get-Content -LiteralPath $recordPath -Raw | ConvertFrom-Json
foreach ($record in $records) {
    $process=Get-Process -Id $record.Id -ErrorAction SilentlyContinue
    if ($process -and $process.Path -eq $record.Path -and [Math]::Abs(($process.StartTime - [datetime]$record.StartTime).TotalSeconds) -lt 1) {
        # Next and the Windows venv launcher can own child processes. Capture the
        # descendants before stopping their verified launcher-owned parent.
        $pending = [System.Collections.Generic.Queue[int]]::new()
        $children = [System.Collections.Generic.List[int]]::new()
        $pending.Enqueue($process.Id)
        while ($pending.Count -gt 0) {
            $parentId = $pending.Dequeue()
            foreach ($child in @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$parentId" -ErrorAction SilentlyContinue)) {
                if ($child.CreationDate -ge $process.StartTime) {
                    $children.Add([int]$child.ProcessId)
                    $pending.Enqueue([int]$child.ProcessId)
                }
            }
        }
        for ($index=$children.Count-1; $index -ge 0; $index--) {
            Stop-Process -Id $children[$index] -ErrorAction SilentlyContinue
        }
        Stop-Process -Id $process.Id
    }
}
Remove-Item -LiteralPath $recordPath
Write-Host 'Stopped the processes recorded by run-local.ps1.'

