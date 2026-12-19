# Release readiness

| Area | Evidence and decision |
|---|---|
| ACC comparison | [Recorded result](../reports/acc-current/summary.md) and [checks](../reports/acc-current/acceptance.json) |
| Live monitoring | Compare frame IDs, elapsed time and gap curves during a supervised run |
| Recovery | [Recorded drill](recovery.json) resumed steps 4 through 6 after process exit. Live CARLA recovery remains to be exercised |
| Extended operation | The interrupted campaign retained 46 successful cycles and about 1.87 hours of cycle time. Keep that history separate from a fresh unattended qualification run |
| Quality | [Merged repair](https://github.com/S-PADMANABAN-2001/DriveScenario-Lab/pull/2) and [main scan](https://sonarcloud.io/dashboard?id=S-PADMANABAN-2001_DriveScenario-Lab) |
| Submission | Include six hours of agent activity, recovery evidence, the short video and the organizer feedback form |

The integrated launcher schedules Tirion decisions and Sonar checks between ACC blocks. Inspect the timestamped agent log alongside cycle time.
