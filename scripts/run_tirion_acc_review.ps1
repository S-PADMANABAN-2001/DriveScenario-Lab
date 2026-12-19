$ErrorActionPreference = 'Stop'
$repo = 'G:\NightShift_H\DriveScenario-Lab'
$prompt = Get-Content (Join-Path $repo 'prompts\tirion-acc-review.md') -Raw
$reviewRoot = Join-Path $repo 'runs\tirion-reviews'
New-Item -ItemType Directory -Force $reviewRoot | Out-Null
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
$resultPath = Join-Path $reviewRoot "acc-review-$stamp.result.json"
$logPath = Join-Path $reviewRoot "acc-review-$stamp.log"
& (Join-Path $repo 'scripts\tirion.ps1') --prompt $prompt --format result-json --result-file $resultPath --timeout 300 *> $logPath
$exitCode = $LASTEXITCODE
Write-Output "review_log=$logPath"
Write-Output "review_result=$resultPath"
Write-Output "exit_code=$exitCode"
if ($exitCode -ne 0 -and (Test-Path $logPath)) { Get-Content $logPath -Tail 80 }
exit $exitCode
