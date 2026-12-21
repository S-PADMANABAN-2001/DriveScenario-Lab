# DriveScenario Lab demo · 2 minutes 50 seconds

Record the visual report, a terminal and the Sonar dashboard. Hide credentials and notifications. Label the saved dashboard clips and any time cuts.

## 0:00–0:25 · The road problem

Open reports/campaign-20261220/visual/report.html. Say “A slower car enters our lane. We compare two following intervals in CARLA to see when the controller requests braking.”

## 0:25–0:50 · The measured difference

Show the camera panels, LiDAR and brake chart. Say “The candidate requested braking at 0.6 seconds, compared with 0.9 seconds for the baseline. The smallest positive gap increased from 7.175 to 9.926 meters in this pair.”

## 0:50–1:20 · Agents at work

Play a saved dashboard clip from reports/campaign-20261220/demo. Open agents/Analyst-decision.json, Planner-decision.json and workflow-result.json in the same evidence folder. Say “Omega passes measurements to local model roles. The planner chooses a permitted speed. The quality reviewer reads Sonar and held publication because no finding matched the approved repair policy.”

## 1:20–1:45 · Tirion and Sonar

Show the earlier merged PR #2 at https://github.com/S-PADMANABAN-2001/DriveScenario-Lab/pull/2 and the Sonar dashboard. Show the passing main quality gate. Explain that the earlier UTC repair is separate from this campaign, which merged no changes. Show a saved Tirion result if available.

## 1:45–2:20 · Recovery

Run the controlled drill on copied evidence.

~~~powershell
.\scripts\recovery_drill.ps1 -Run acc-cutin-20261221T033155Z
~~~

Show the resumed requirements, security and package steps. Show recovery-actions.jsonl for the actual campaign interruption and restart.

## 2:20–2:50 · Morning report

Open reports/campaign-20261220/morning-report.md. Say “The campaign completed 151 accepted pairs and six hours of credited cycle work over about seven hours and forty minutes. It preserved interruptions and recovery records. The next step is broader scenario coverage.”