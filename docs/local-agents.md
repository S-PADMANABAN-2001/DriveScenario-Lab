# Local agent operation

The ACC workflow uses Qwen2.5 1.5B Instruct Q4_K_M through llama.cpp on CPU. Model files and runtime live in `G:\NightShift_H\tools\local-llm`. The manifest records the model revision and SHA-256. No hosted inference key is required.

Omega runs the Analyst, Planner and Quality roles with locally generated structured decisions. The Planner selects a bounded lead speed. Quality can request a repair for the supported UTC issue. Tirion uses the same local server to propose the replacement. The patch is checked against the permitted transformation, and publication requires passing checks for the exact pull-request commit. Unsupported findings remain open for review.

The local server binds to 127.0.0.1:9931 and is started only during agent work. CARLA is stopped while the model runs. The Tirion route is `llamacpp`. Its `gpt-4o` model identifier is a compatibility alias for the local Qwen weights, as shown by the served model path in Tirion results. It does not call OpenAI.

Run from PowerShell in the repository:

```powershell
.\scripts\start_nightshift.ps1
```

Resume a specific session using its actual directory:

```powershell
.\scripts\start_nightshift.ps1 -ResumeSession 'G:\NightShift_H\DriveScenario-Lab\runs\SESSION_NAME'
```

The supervisor records successful cycle time separately from cooldowns and agent inference. A passing cycle requires the simulation, acceptance, security and artifact checks. Inspect `soak.jsonl`, `checkpoint.json`, each `agents-*` decision and result file, and the morning report. Historical sessions may contain collection-only cycles and must not be presented as six hours of autonomous agent activity. A fresh session provides an unambiguous record. Local model output is advisory and can be inaccurate. Review findings and evidence before presenting it.
