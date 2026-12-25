# Specification: Approach Review Analyst

Status: approved on 2026-12-24, with the 13 fixes listed under Changes at approval.

## Problem
A safety analyst has thousands of recorded approaches and a few hours. A dashboard can say that an approach was unusual. It does not say which reading was unusual, how far it was from normal, or whether crews have reported the same situation before. This system answers those three questions and shows its evidence.

## User
The main user is a flight safety analyst.

## User stories
1. As a safety analyst, I open a queue of flagged approaches so that I review the approaches that are most likely unusual first. The queue sorts by one minus the probability of nominal. That number is not a measure of risk.
2. As a safety analyst, I see the exact readings behind a flag so that I can check the claim myself.
3. As a safety analyst, I approve, edit or reject the draft so that no AI text becomes a record without me.

## Functional requirements
FR 01. The detector returns a class, a calibrated probability and the model version for each approach.

FR 02. The MCP server exposes four read only tools: get_approach_summary, get_sensor_evidence, compare_to_normal and search_similar_reports. The normal range is the 5th to 95th percentile of nominal training approaches, for each variable and each second.

FR 03. The output schema stores each claim as a separate item. Each item cites a sensor value or an ASRS report number.

FR 04. Python code compares each cited number with the source and blocks the draft when one is wrong. It also blocks a draft that has a number with no citation.

FR 05. The agent returns "insufficient evidence" when a required sensor is missing, or when the top probability is under a limit chosen on validation data. When no similar ASRS report exists, the draft omits that section only.

FR 06. The agent never blames a pilot and never states a cause that the data cannot show. A blocked phrase test and one question in the hand grading check this.

FR 07. The system stores the original draft, the final text, the reviewer and the time. The number checker runs again on the final text and warns the analyst about a mismatch.

FR 08. An AI grader scores drafts with a written rubric. Manisha grades each of her 10 drafts before she sees the AI grade.

## Acceptance criteria
AC 01. Zero drafts with a wrong number reach the analyst in the 100 case test set. A script that shares no code with the checker counts them, and the hand grading counts them again. The report states that zero errors in 100 cases still allows a true rate near 3 percent.

AC 02. Zero records are saved without an analyst decision.

AC 03. The report compares fixed limits, logistic regression and LightGBM on the same held out approaches, with confidence intervals.

AC 04. Manisha has graded 10 drafts by hand, and the report shows how often the AI grader agreed with her.

## Out of scope
1. Live airline operations.
2. Private or employer data.
3. Any automatic decision without a person.

## Changes at approval
1. Gate 2 starts with a budget alert and a small Bicep file for AI Search and Azure OpenAI, because Gates 2 and 3 need both services.
2. The region, model names and budget are decided at the start of Gate 2, because Gate 0 allows no cloud work.
3. The queue sorts by how likely an approach is to be unusual, not by risk.
4. The project says "unusual approaches" and not "risky landings", because each record is a 160 second window near 1,000 ft.
5. FR 08 defines the AI grader that AC 04 mentions.
6. FR 02 defines the normal range.
7. FR 05 defines weak support.
8. The evaluation plan defines the 60 complete cases.
9. FR 04 blocks numbers that have no citation.
10. AC 01 uses an independent count.
11. FR 03 checks claims as separate items.
12. FR 06 has a phrase test and a grading question.
13. FR 07 checks the final text again.

## Changes after approval
1. 2026-12-24: Items 1 and 2 above no longer apply. Gate 2 runs on Manisha's computer with no cloud service, and a local word search replaces Azure AI Search. Manisha asked to use Azure only where it is needed and to keep the cost low. The region, the budget and the list of Azure services are decided before Gate 5.

2. 2026-12-24: compare_to_normal no longer covers altitude and total pressure. Both follow the airport's elevation, so a normal approach to a high airport looked far above the normal range. Heading and course were already left out, because they depend on the runway. get_sensor_evidence still returns all 20 variables.

3. 2026-12-25: Manisha chose to grade 10 drafts and not 50 (FR 08, AC 04). The first goal of 50 was not met. The report must say this, and must say that 10 drafts are too few for a firm agreement rate.

## Known risk
The labels may come from fixed limits on the same variables. If the audit shows that, a high model score only means the model relearned those limits. The story should then lead with trustworthy explanations.
