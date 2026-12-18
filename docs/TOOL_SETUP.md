# Tool setup and current readiness

Tool binaries, package caches, setup logs and tool state are under `G:\NightShift_H`. The wrappers in `scripts/` set the G:-resident state paths before launching Omega or Tirion.

| Tool | Installed/configured | Current use or blocker |
|---|---|---|
| CARLA | Existing 0.9.11 installation and Python 3.7.9 environment at the user-supplied F: paths; left unchanged. | ACC cut-in scenario runs with synchronized CARLA actor/map ground truth. |
| Node.js | v22.23.5 under `G:\NightShift_H\tools\node-v22.23.5-win-x64`; official archive SHA-256 verified during installation. | Runtime required by Omega. |
| Omega | CLI 1.0.1 under `tools\omega-cli`; `@future-agi/omega-core`, `omega-sdk`, `omega-memory` 1.5.0 in the project; npm cache is on G:. | `scripts\omega.ps1 doctor` runs with `OMEGA_HOME` on G:. No model provider is configured, so no model-backed run has been made. Use the hidden local login prompt when ready; never pass a key as a command-line value or into chat. |
| Tirion | CLI 0.5.0.983 under `tools\tirion`; `TIRION_HOME` is on G:. Workspace confirmed as `G:\NightShift_H\ODD-Sentinel`. | Git checkpoint prerequisite is met with portable Git 2.56.1. Provider authentication is still required for a code task. |
| Portable Git | MinGit 2.56.1 under `tools\mingit-2.56.1`; Git for Windows release SHA-256 verified. This is used through `scripts\tirion.ps1` without changing system Git. | Tirion doctor recognizes v2.56.1 and the repo workspace. |
| SonarQube Cloud | Not connected. | Cloud analysis needs a connected GitHub repository and project token. The repository remains local by user instruction; do not add a remote or publish it without direction. |

Setup logs are in `G:\NightShift_H\logs\setup\`. Exact commands and outcomes are recorded there; secrets are not written into those logs. Generated simulation runs are ignored by Git and remain under `runs/`.

## Useful local commands

```powershell
G:\NightShift_H\ODD-Sentinel\scripts\omega.ps1 doctor
G:\NightShift_H\ODD-Sentinel\scripts\omega.ps1 auth status
G:\NightShift_H\ODD-Sentinel\scripts\tirion.ps1 doctor
```

To configure a provider, run its guided local login command and enter the credential in the prompt. A provider login is a prerequisite, not evidence that the tool integration itself is complete; M4 still requires a real Omega workflow, a Tirion code change, and a SonarQube quality gate.
