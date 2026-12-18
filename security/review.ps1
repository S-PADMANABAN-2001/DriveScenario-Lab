# Local ACC security review (bounded static checks)
$ErrorActionPreference = 'Stop'
$repo = 'G:\NightShift_H\DriveScenario-Lab'
$git = 'G:\NightShift_H\tools\mingit-2.56.1\cmd\git.exe'
$report = Join-Path $repo 'security\latest-review.json'
$issues = @()
$files = Get-ChildItem "$repo\src", "$repo\scripts" -Recurse -File | Where-Object { $_.Extension -in '.py','.ps1','.js','.mjs' }
foreach ($file in $files) {
  $content = Get-Content $file.FullName -Raw
  if ($content -match '-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----|(?i)(api[_-]?key|secret|token)\s*[:=]\s*["''][A-Za-z0-9_-]{24,}') { $issues += @{file=$file.FullName;severity='high';rule='possible hardcoded credential'} }
}
$priorPreference = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$diff = & $git -C $repo diff --check 2>&1
$exit = $LASTEXITCODE
$ErrorActionPreference = $priorPreference
$result = @{checked_utc=[DateTime]::UtcNow.ToString('o');scope='Local secret-pattern and whitespace checks only; not a penetration test or complete dependency audit.';findings=$issues;diff_check_exit=$exit;diff_output=@($diff)}
$json = $result | ConvertTo-Json -Depth 6
$json = $json.Replace("`r`n", "`n")
[IO.File]::WriteAllText($report, $json + "`n", (New-Object Text.UTF8Encoding($false)))
if ($issues.Count -gt 0 -or $exit -ne 0) { throw "Security review failed; see $report" }
Write-Output "PASS: no credential patterns or whitespace errors. Report: $report"
