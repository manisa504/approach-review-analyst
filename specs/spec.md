# Specification: Approach Review Analyst

Status: draft. Manisha approves this file before Gate 0 starts.

## Problem
A safety analyst has thousands of recorded approaches and a few hours. A dashboard can say that an approach was unusual. It does not say which reading was unusual, how far it was from normal, or whether crews have reported the same situation before. This system answers those three questions and shows its evidence.

## User
The main user is a flight safety analyst.

## User stories
1. As a safety analyst, I open a queue of flagged approaches so that I review the riskiest ones first.
2. As a safety analyst, I see the exact readings behind a flag so that I can check the claim myself.
3. As a safety analyst, I approve, edit or reject the draft so that no AI text becomes a record without me.

## Functional requirements
FR 01. The detector returns a class, a calibrated probability and the model version for each approach.

FR 02. The MCP server exposes four read only tools: get_approach_summary, get_sensor_evidence, compare_to_normal and search_similar_reports.

FR 03. Every factual sentence in a draft cites a sensor value or an ASRS report number.

FR 04. Python code compares each cited number with the source and blocks the draft when one is wrong.

FR 05. The agent returns "insufficient evidence" when support is weak.

FR 06. The agent never blames a pilot and never states a cause that the data cannot show.

FR 07. The system stores the original draft, the final text, the reviewer and the time.

## Acceptance criteria
AC 01. Zero drafts with a wrong number reach the analyst in the 100 case test set.

AC 02. Zero records are saved without an analyst decision.

AC 03. The report compares fixed limits, logistic regression and LightGBM on the same held out approaches, with confidence intervals.

AC 04. Manisha has graded 50 drafts by hand, and the report shows how often the AI grader agreed with her.

## Out of scope
1. Live airline operations.
2. Private or employer data.
3. Any automatic decision without a person.

## Known risk
The labels may come from fixed limits on the same variables. If the audit shows that, a high model score only means the model relearned those limits. The story should then lead with trustworthy explanations.
