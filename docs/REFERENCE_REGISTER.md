# Reference register

These sources justify the problem framing; they do not establish our POC thresholds or prove the exact demo scenario will occur in production. Recheck source version and cite the specific relevant section in the report.

| ID | Source | Use in DriveScenario Lab | Boundary |
|---|---|---|---|
| REF-ACC-01 | [IIHS: Adaptive cruise control, road and track tests](https://www.iihs.org/news/detail/iihs-examines-driver-assistance-features-in-road-track-tests) | Describes ACC following-distance function and reports that tested systems were not ready for speed control in all traffic situations. | Study findings are not proof of a specific cut-in failure in our demo vehicle. |
| REF-ACC-02 | [EU Road Safety Thematic Report: ADAS](https://road-safety.transport.ec.europa.eu/system/files/2022-04/Road_Safety_Thematic_Report_ADAS_2021.pdf) | Discusses ACC/LC limitations and context such as curves and driver understanding. | Broad review; avoid overgeneralizing to every system. |
| REF-CARLA-01 | [CARLA 0.9.11 Python API](https://carla.readthedocs.io/en/0.9.11/python_api/) | API reference for 0.9.11 actor and sensor integration. | Installed API/environment still must be probed locally. |
| REF-CARLA-02 | [CARLA Sensors reference](https://carla.readthedocs.io/en/0.9.10/ref_sensors/) | Explains lane-invasion sensor's OpenDRIVE/map basis and caveats. | 0.9.10 page used for sensor principle; validate against local 0.9.11 behavior. |

## Citation record in each run
Store `reference_id`, URL, title, relevant section/page, access date, and how the source supports the specific claim. Cite sources near the narrative claim in the UI/report. Keep source-derived context separate from measured CARLA outputs and our authored demo parameters.
