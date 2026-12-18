$ErrorActionPreference = 'Stop'
$repo = 'G:\NightShift_H\DriveScenario-Lab'
$prompt = Get-Content (Join-Path $repo 'prompts\tirion-acc-review.md') -Raw
& (Join-Path $repo 'scripts\tirion.ps1') --prompt $prompt
exit $LASTEXITCODE
