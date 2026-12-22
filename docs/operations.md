# Operations

## Runtime requirements

The launcher targets a Windows workstation with PowerShell, Git Credential Manager, an NVIDIA GPU, and the following layout.

| Component | Location |
| --- | --- |
| Checkout | G:\NightShift_H\DriveScenario-Lab |
| Node.js 22 | G:\NightShift_H\tools\node-v22.23.5-win-x64 |
| CARLA 0.9.11 | F:\CARLA_0.9.11 |
| Python 3.7.9 with CARLA bindings | F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env |
| llama.cpp and Qwen2.5 1.5B Instruct Q4_K_M | G:\NightShift_H\tools\local-llm |

Install the pinned Omega packages with npm ci from the checkout. The simulator, model weights, Tirion installation, and credentials are external dependencies. Configure Tirion’s llamacpp route for the local server. The gpt-4o identifier on this route is a compatibility alias for local Qwen inference.

Reserve ports 2000 for CARLA, 8766 for the dashboard, and 9931 for inference. The supervisor starts CARLA itself and runs CPU inference between simulation windows. The agent preflight checks the decision workflow independently of CARLA.

## Campaign lifecycle

~~~powershell
.\scripts\start_nightshift.ps1 -VerifyOnly
.\scripts\start_nightshift.ps1 -DurationHours 6
~~~

Keep the launcher terminal open. The supervisor finishes the current pair after 30 minutes of work, shuts down CARLA for five minutes, and checks memory before continuing. Only passing cycle durations count toward the target. Cooling, failed attempts, and agent reviews are excluded.

## Resume an interrupted session

Use the original session directory printed by the launcher. Replace the timestamp below with the interrupted session’s timestamp.

~~~powershell
.\scripts\start_nightshift.ps1 -ResumeSession 'G:\NightShift_H\DriveScenario-Lab\runs\acc-soak-YYYYMMDDTHHMMSSZ'
~~~

Keep the event log, checkpoint, and Omega state together. A partial simulation may need to repeat. Completed pairs retain their credit. Driver recovery allows one retry per two hours after a ten-minute cooling period and resource checks. Repeated driver resets and unknown failures require operator review.

## Inspect results

| Artifact | Purpose |
| --- | --- |
| morning-report.html | Campaign totals, comparison chart, and review history |
| soak.jsonl and recovery-actions.jsonl | Timestamped workflow events and recovery actions |
| checkpoint.json | Last completed cycle and pending work |
| agents-*/ | Model decisions, Sonar findings, and publication outcomes |
| report.html and requirements-validation.json | Pair comparison and requirement results |
| artifact-manifest.json | Inventory of recorded evidence |

The [recovery drill](../scripts/recovery_drill.ps1) operates on a copy of a local paired run. It stops after report generation and checks that resumption begins with requirements validation.

## Code quality

GitHub Actions reads the SONAR_PROJECT_KEY and SONAR_ORGANIZATION repository variables and the SONAR_TOKEN secret. Use CI-based Sonar analysis with automatic analysis disabled. Python tests produce coverage data. Static analysis also covers PowerShell and JavaScript.

The supervised workflow enables repair mode. With GitHub write access, an eligible repair can open and merge a pull request. Publication requires a matching patch, unchanged base, passing checks on the proposed commit, and no open pull-request findings. A held decision leaves the code unchanged.

## Technical references

[CARLA 0.9.11 Python API](https://carla.readthedocs.io/en/0.9.11/python_api/) documents the simulator interfaces. [IIHS road and track research](https://www.iihs.org/news/detail/iihs-examines-driver-assistance-features-in-road-track-tests) provides context for ACC testing. The scenario parameters and acceptance thresholds are project-defined.
