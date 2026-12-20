# DriveScenario Lab • 2 minutes 50 seconds

Record at 1080p. Prepare the final pair report, morning report, terminal and GitHub tabs. Hide notifications and credentials. Label recorded footage and any time cuts.

## 0:00–0:20 • A car cuts in

Show the two camera panels in runs/acc-cutin-20261220T100604Z/report.html. Say “A slower car enters your lane. Would a longer following interval give the vehicle more room to respond? We compared the current setting against one proposed change in CARLA.”

## 0:20–0:45 • What changed

Show the brake trace and LiDAR. Say “The baseline asks for 1.2 seconds. The candidate asks for 1.8. In this pair the candidate requested braking three tenths of a second earlier. The smallest positive gap grew by 2.751 meters. CARLA supplied the vehicle positions. The camera and LiDAR let us inspect the event.”

## 0:45–1:10 • Who decides

Open an agents folder. Show evidence.json, Analyst-decision.json, Planner-decision.json and scenario.json. Say “Omega hands the measurements to local Qwen roles. The analyst reads recent evidence. The planner picks a permitted speed. A quality reviewer reads Sonar results. This campaign repeated one speed. We added a coverage rule for future runs.”

## 1:10–1:40 • Code review

Show merged PR #2, its timestamp diff, both successful checks and the Sonar main gate. Show a real Tirion result with personal details hidden if available. Say “This earlier repair illustrates our narrow change policy. Tirion proposes a UTC correction. The publisher checks the exact change and the PR checks. In the overnight session all 17 review decisions held publication.” Never imply a new PR was generated during the session.

## 1:40–2:15 • Pull the plug

Record the command below from the repository. Show the checkpoint and resumed steps. Say “This is a controlled stop using copied evidence. Omega resumes at requirements, checks security and packages the result. The simulator and report stages stay complete.” Then show cycle 139 in soak.jsonl alongside recovery-actions.jsonl. Explain the supervisor was upgraded and relaunched after the crash.

~~~powershell
.\scripts\recovery_drill.ps1 -Run acc-cutin-20261220T100604Z
~~~

## 2:15–2:50 • Morning decision

Show the morning report, result.json and the failure history. Say “We collected 172 accepted pairs and six hours of successful cycle work over a campaign lasting about 21 and a half hours. Some restarts required help. Our next decision is to test other closing speeds and comfort limits before recommending the change.” End on the evidence links.
