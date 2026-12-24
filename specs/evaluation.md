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
| Training | 2001-01 to 2003-03 | 71,127 |
| Validation | 2003-04 to 2003-09 | 12,821 |
| Test | 2003-10 to 2004-09 | 12,217 |
| Excluded | Dated 1998, 2009 or 2010 | 1,139 |

Change on 2026-12-24, before any model was trained: the 1,133 rows dated 2009 and 2010 moved from a later period check to excluded. 91 of them are exact copies of training rows dated 7 or 8 years earlier, so those dates cannot be trusted. Second change on 2026-12-24, after a first training run and before any test scoring: all rows of aircraft 657 left training (2,282 rows) and validation (245 rows). Every one of its approaches before 2003 is labeled speed high, although its speeds match normal approaches. The test period has no rows of this aircraft. The first training run used those rows, and its models were discarded. The counts above also leave out the later copy of each identical pair, which removes 4 training rows and 2 test rows.

The 6 rows dated 1998 were excluded from the start, because their date is probably a clock fault.

## Data rule
The audit, training, evaluation and tests use real data only. The public demo is the one exception. It uses synthetic sensor traces, and it says so on the screen. No result in a report comes from synthetic data.

## Rules
1. Choose models and limits on validation data only.
2. Score the test split once.
3. Report confidence intervals for the main comparison.
4. List failures with examples.
5. Say clearly when a simpler method wins.

## Gate 1 rules
Written on 2026-12-24, before any detector was trained.

1. Remove the later copy of each identical pair inside training and test.
2. Every detector uses the same summary features of the 160 second window. The features leave out airport, aircraft, date, course and heading, so that a detector cannot use the place or the time.
3. Fixed limits: one limit for each unusual class. Training rows set each limit, and validation rows choose the variable. When two rules fire, the rule with the higher validation precision wins.
4. A small tree with three levels for each class is reported as an extra simple baseline, because it did well on flaps late at Gate 0.
5. Logistic regression and LightGBM train on training rows. Validation log loss chooses their settings.
6. Validation rows then calibrate the probabilities and choose one decision weight for each class to maximize macro F1. Validation scores are therefore optimistic, and only test scores count.
7. The detector with the best validation macro F1 becomes the project's detector. The test result does not change that choice.
8. The frozen settings and model checksums are committed before the test run. The code refuses a second test run.
9. Confidence intervals are 95 percent, from 2,000 resamples of whole flight days. Differences between detectors use the same resamples.
10. Calibration error uses 15 groups of equal size and the probability of the most likely class. False alarms are nominal approaches that a detector flags, for each 1,000 approaches scored.
