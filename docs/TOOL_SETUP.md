# Code quality operations

The installed Windows environment uses Node 22, Omega 1.5, Git Credential Manager and signed-in Tirion under G:\NightShift_H. GitHub Actions uses SONAR_PROJECT_KEY and SONAR_ORGANIZATION repository variables and a SONAR_TOKEN secret. Disable automatic Sonar analysis when using CI analysis.

## Run from the checkout

~~~powershell
$node = 'G:\NightShift_H\tools\node-v22.23.5-win-x64\node.exe'
$key = 'S-PADMANABAN-2001_DriveScenario-Lab'
& $node scripts/run_omega_quality.mjs --project $key --pull-request 1 --collect-only
& $node scripts/run_omega_quality.mjs --project $key --pull-request 1
& $node scripts/run_omega_quality.mjs --project $key --repair
~~~

Choose one invocation after setting the variables. Collection reads up to 100 findings. Review sends up to five to Tirion. Repair reads main and uses GH_TOKEN or Git Credential Manager. The account needs contents and pull request write access. Tirion uses the signed-in provider quota.

## Automatic repair policy

Omega selects python:S6903 in src/build_replay_report.py. Tirion edits an isolated copy. An exact comparison permits only the timezone-aware replacement preserving the UTC Z suffix. Other rules remain review-only. Each accepted proposal gets a separate branch and pull request. Omega checks SonarCloud Code Analysis and sonar-analysis for the proposed commit, requires a clean single-commit PR against the original base, and checks for open PR findings. It sends the expected head SHA to GitHub for a squash merge.

Missing checks, changed content, authentication errors or timeout require inspection. Inspect runs/quality-reviews before retrying. An existing branch for the same base can block another attempt. Quality checkpoints are for inspection. Require both checks and an up-to-date branch in GitHub branch protection to enforce the policy for other merge paths.

CI measures Python coverage. PowerShell and Node are excluded from coverage metrics and included in static analysis. The loopback dashboard has an HTTP rule exception for python:S5332. Keep it on 127.0.0.1. Review main separately after each merge.
