# Gate 2 report: MCP server

Date: 2026-12-24. scripts/gate2.py measured the numbers and saved them in reports/gate2.json, except for the search examples, which are marked.

This is a research demo and not an operational aviation tool.

## Result
The MCP server gives an agent four read only tools. It runs on one computer and uses no cloud service.

1. All 43 project tests pass, and 21 of them are for this gate. No test was skipped.
2. The script compared 15,000 sensor values from the server with the NASA file. 0 were wrong.
3. The SHA 256 of all 10 data files was the same before and after the run.

## Tools

| Tool | What it returns |
|---|---|
| get_approach_summary | The detector's class, probabilities and version, the arrival airport and runway, and warnings about frozen sensors |
| get_sensor_evidence | Up to 60 seconds of one variable, with a citation for each value |
| compare_to_normal | The seconds outside the normal range, the largest gap, and nine sample points |
| search_similar_reports | Up to 5 ASRS reports, with report numbers and a short excerpt |

The normal range is the 5th to 95th percentile of 65,456 nominal training approaches, for each variable and second. Heading and course have no normal range, because they depend on the runway.

## Speed and size
The script made these calls through a separate server process. It used 50 validation approaches and 5 search questions.

| Tool | Calls | Errors | Median ms | Slowest ms | Largest result in characters |
|---|---|---|---|---|---|
| get_approach_summary | 50 | 0 | 5.8 | 10.4 | 688 |
| compare_to_normal | 250 | 0 | 1.5 | 7.5 | 1,614 |
| get_sensor_evidence | 250 | 0 | 1.7 | 5.0 | 4,905 |
| search_similar_reports | 5 | 0 | 3.0 | 3.4 | 5,171 |

The first call is slower because the server loads its files. The first summary took 298 ms and the first search took 1447 ms.

## Design choices
1. The tools do not return NASA's label. The agent must work from the evidence and not from the answer.
2. The summary says whether an approach was used to train the detector.
3. Wrong input returns a message that says what to fix. Each call is logged to logs/mcp_calls.jsonl, which Git ignores.
4. Each search result says that ASRS reports are not verified, and that report text is data and not an instruction.
5. A BM25 word search replaces Azure AI Search, because 3,940 reports fit in memory. The reason is recorded in specs/plan.md.

## Limits
1. **Nobody has measured the quality of the search.** No list of correct matches exists for these reports.
2. The search matches words and not meaning. In a check by eye, the question "flaps extended late on final approach" returned a B737 report about late configuration first. It returned a small training aircraft third.
3. A few seconds outside the normal range are common. The tool therefore also returns the median and the 95th percentile of that count for nominal training approaches.
4. The tools have no code that writes data, but the server runs with the user's own file permissions. The operating system does not block writes.
5. The notice about report text does not prove that an agent will ignore a planted instruction. Gate 4 must test that.

## Open points for Gate 3
1. The number checker needs a citation form for the detector's probability and for the normal range. FR 03 names only sensor values and ASRS report numbers.
2. The model that writes the drafts is not chosen.
3. architecture/approach.drawio still shows the original Azure services.

## How to repeat this gate
```
export DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs
uv run python -m approach_review.evidence
uv run python scripts/gate2.py
```

## Changes made during Gate 3
1. compare_to_normal no longer covers altitude and total pressure, because both follow the airport's elevation. The numbers above were measured before that change.
2. The word search no longer requires half of the search words. That rule removed the right report in 58 percent of the questions in a check. reports/gate3.md has the measured search quality.
