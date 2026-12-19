# Tool setup and integration status

All project tool state, caches, logs, and outputs stay under `G:\NightShift_H`. The repo is `G:\NightShift_H\DriveScenario-Lab`; the supplied CARLA install and Python 3.7.9 environment remain on F:.

| Tool | Installed/configured | What remains |
|---|---|---|
| CARLA | CARLA 0.9.11 with the user-supplied environment | ACC case runs against CARLA ground truth plus RGB/LiDAR capture. Four cycles passed in the first six-hour attempt; the fifth stopped at an RPC timeout. |
| Omega | Omega 1.5.0 package + CLI, Node 22 on G:, G:-resident state; tool-driven workflow/checkpoints implemented | Deterministic tools run without a model provider. It does not pretend to make LLM judgments. |
| Tirion | Tirion CLI 0.5.0.983 on G:, wrapper selects the G: workspace, `TIRION_HOME`, `TIRION_SETTINGS_PATH`, and MinGit 2.56.1; ChatGPT sign-in complete | One bounded ACC review task is ready under `prompts/tirion-acc-review.md`; a recorded Tirion-assisted code task and Omega handoff remain. |
| MinGit | MinGit 2.56.1 on G: | Used by project wrappers and GitHub operations. |
| GitHub | `origin` points to `https://github.com/S-PADMANABAN-2001/DriveScenario-Lab.git` | The remote starter commit and MIT license have been merged; main is tracking the GitHub origin. |
| SonarQube Cloud | Public repo imported on the Free plan; GitHub variables and `SONAR_TOKEN` secret configured; workflow run succeeded with quality-gate wait enabled | Review/fix findings through the planned Omega/Tirion loop and preserve the passing main-branch gate. |

## Tirion

Check readiness:

```powershell
G:\NightShift_H\DriveScenario-Lab\scripts\tirion.ps1 doctor
G:\NightShift_H\DriveScenario-Lab\scripts\tirion.ps1 auth status
```

To choose and sign in to your ChatGPT account, run the interactive setup:

```powershell
G:\NightShift_H\DriveScenario-Lab\scripts\tirion.ps1 auth login --setup
```

Choose OpenAI ChatGPT sign-in and complete it in the browser. Check with `G:\NightShift_H\DriveScenario-Lab\scripts\tirion.ps1 auth status`. Do not put a credential in chat, a command argument, or a tracked file. Then run the bounded ACC review:

```powershell
G:\NightShift_H\DriveScenario-Lab\scripts\run_tirion_acc_review.ps1
```

The prompt asks Tirion to review a narrow set of ACC files, avoid CARLA/soak runs, and report findings for human review. It does not authorize Tirion to commit or push.

## SonarQube Cloud

1. The repository is imported into the public SonarQube Cloud project on the Free plan.
2. GitHub repository variables `SONAR_ORGANIZATION` and `SONAR_PROJECT_KEY` and secret `SONAR_TOKEN` are configured.
3. The GitHub Actions workflow scans `src` and `scripts` and waits for the quality gate. The first run succeeded. Future failed runs must be triaged; a successful run is evidence for the gate status.

The GitHub Actions workflow uses the official SonarQube scan action and scanner quality-gate wait option. The result appears in the Actions run and SonarQube Cloud project after account setup. No token is stored in this repo.

## Six-hour soak

`runs/acc-soak-20261218T221741Z/soak.jsonl` preserves the first attempt: cycles 1â€“4 passed and cycle 5 failed when CARLA timed out during `world.tick()`. The runner stopped as designed and retained the cycle logs. The collector now allows 30 seconds for CARLA RPC calls; the runner restarts its own server every three passing cycles. A new six-hour attempt still needs to complete before claiming a pass.
