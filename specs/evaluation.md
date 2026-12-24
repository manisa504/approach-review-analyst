# Evaluation plan: Approach Review Analyst

Freeze this file before Gate 1. Record later changes with a date and a reason.

## Metrics
Recall, precision and F1 for each class, macro F1, calibration error, false alarms per 1,000 approaches, unsupported claims per draft, correct refusals, latency, and cost per review.

## Baselines
Fixed limits for detection. One prompt with no tools for the written review.

## Test cases
60 cases with complete sensors, 15 from each class, 20 with missing or corrupted sensors, and 20 that the agent should decline.

## Split
Frozen on 2026-12-24. The split uses the date in the flight record, so the test period follows the training period. A split by aircraft or airport would mix past and future flights. The same aircraft appear in most periods, so the test does not measure performance on a new aircraft.

| Part | Period | Rows |
|---|---|---|
| Training | 2001-01 to 2003-03 | 73,413 |
| Validation | 2003-04 to 2003-09 | 13,066 |
| Test | 2003-10 to 2004-09 | 12,219 |
| Excluded | Dated 1998, 2009 or 2010 | 1,139 |

Change on 2026-12-24, before any model was trained: the 1,133 rows dated 2009 and 2010 moved from a later period check to excluded. 91 of them are exact copies of training rows dated 7 or 8 years earlier, so those dates cannot be trusted. The 6 rows dated 1998 were excluded from the start, because their date is probably a clock fault.

## Data rule
The audit, training, evaluation and tests use real data only. The public demo is the one exception. It uses synthetic sensor traces, and it says so on the screen. No result in a report comes from synthetic data.

## Rules
1. Choose models and limits on validation data only.
2. Score the test split once.
3. Report confidence intervals for the main comparison.
4. List failures with examples.
5. Say clearly when a simpler method wins.
