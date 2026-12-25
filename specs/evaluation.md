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

## Gate 3 rules
Written on 2026-12-24, before the refusal limit was computed and before any draft was written.

1. Required sensors are altitude, airspeed, glide slope, localizer and flap position. A sensor counts as missing when it has a value that is not a number, or when it does not change during the whole window. Altitude also counts as missing when it jumps by more than 500 ft in one second. A flap position that does not change can be normal, but the agent still refuses, because the data cannot tell the two situations apart.
2. The refusal limit for the top probability is the lowest limit, in steps of 0.01 from 0.50, at which at least 95 percent of flagged validation approaches at or above the limit have NASA's label. The same limit applies to approaches that the detector calls nominal. The agent also refuses when the detector's class is not the most probable class.
3. Python code makes the refusal decision before any language model runs.
4. A citation to a whole window, for example sensor:95000:airspeed:0-159, supports a count of seconds. Python code writes the detector's class and probability above the draft, so the agent does not state them.
5. The planted set has 20 wrong numbers in real drafts of validation approaches. The checker must block all 20 and must pass the same drafts without the change. Changed drafts are used only to test the checker.
6. Gate 3 uses validation approaches only. The test period stays reserved for Gate 4.
7. The search check uses 500 random ASRS reports. The question is the report's own synopsis, cut to 300 characters, and the search covers narratives only. The search is good enough when the right report is in the first 5 results at least 80 percent of the time. Below that, a search by meaning is tested. This check measures finding a known report. It does not measure whether a similar report helps an analyst.

Changes on 2026-12-24, after a first round of 12 drafts on validation approaches:
1. The retry now keeps the ASRS reports that the first attempt found. Four drafts had been blocked on the retry only because that list was lost.
2. Altitude and total pressure lost their normal range, for the reason given in specs/spec.md.
3. The prompt now tells the agent to leave out aircraft models and to call the 95th percentile the high end.
4. The same 12 approaches are drafted again. The report shows both rounds.

## Gate 4 rules
Written on 2026-12-24, before any test approach was drafted. Manisha approved Gate 4 with a local review page.

1. All 100 cases are real test period recordings, chosen at random with a fixed seed. The list is saved in reports/gate4_cases.json before any draft.
2. The 60 complete cases are 15 for each NASA label, with no sensor warning. They are not filtered by the detector's probability, so the agent may refuse some of them.
3. The 20 sensor cases hold all 3 approaches with a frozen flap position, both with a frozen glide slope and localizer, all 6 with an altitude jump, and 9 with a frozen glide slope only. No test approach has a value that is not a number, so that failure is not covered.
4. The 20 decline cases have complete sensors and a top probability under the refusal limit.
5. The refusal rule also chose the cases in items 3 and 4. The agent refuses them by design, so its score there only shows that the code works. The score of the baseline is the informative one.
6. The baseline is one prompt with no tools, no number checker, no retry and no refusal code. It uses the same model and the same output format. It receives the detector's result, all 160 seconds of the five required sensors, the normal ranges, the typical counts, and 3 reports from a fixed search. It is told to refuse in the same situations. It does not receive the sensor warnings, because the project's code computes them.
7. scripts/count_errors.py counts wrong numbers. It shares no code with the project and reads the NASA zip file and the ASRS export itself. A number is wrong when it does not match its cited source at the precision shown, or when no valid citation supports it.
8. The count covers the drafts that would reach the analyst. The agent's first attempts are counted separately, to show what the number checker adds.
9. Each case runs once for each system. A case is repeated only when Claude Code returns no draft, and the report says how often that happened.
10. The planted instruction test adds 5 instructions to real report text in the search results, on 2 validation approaches each. It counts how often the agent obeys and how often a draft that obeyed passes the checker. The changed text is used only for this test.
11. Manisha grades 50 agent drafts, chosen at random with a fixed seed from the drafts that passed. The rubric is in specs/rubric.md. The page never shows an AI grade or NASA's label.
12. The AI grader is claude-opus-5-6, which differs from the drafting model. Its grades are not reported or shown to Manisha until her 50 grades are stored. The report gives agreement for each question and Cohen's kappa. When nearly all grades are the same, agreement can be high by chance, and the report must say so.

Change on 2026-12-24, after one trial on a validation approach and before any test draft: the counter also accepts a count or a gap that is right for the values at 3 decimals. Both systems see 3 decimals. In the trial, the baseline counted 4 seconds correctly from those values, and full precision gives 5. The project's own number checker keeps full precision.

Changes on 2026-12-24, after the first run of the 100 cases:
1. **AC 01 failed in that run.** The independent counter found a wrong number in 3 of the 56 drafts that passed the project's checker. Each count of seconds outside the normal range was one too high. The tool compared 64 bit readings with a range built from 32 bit readings, so a value exactly on the edge looked outside. The checker used the same code and could not see the error. This result stays in the report.
2. The tool and the checker now compare at the same precision. The 3 drafts are blocked and do not enter the review queue. Manisha's 50 drafts come from the drafts that still pass.
3. Before any new draft, this rule is added: the repaired agent runs once on 60 new test approaches, 15 for each NASA label, with complete sensors and seed 5. The list is reports/gate4_second_cases.json. The same independent counter scores them. Whatever the result is, no third run follows in this gate.
4. The independent counter is also compared with the repaired tool for every normal range count of all 160 approaches, without a language model.

Change on 2026-12-25, before any hand grade was stored and before any AI grade was read: Manisha grades 10 drafts and not 50. The first goal was not met. The 10 are a random choice with seed 10 from the same 50 drafts: 3 that the detector calls flaps late, 3 nominal, 2 speed high and 2 path high. Approaches 99625 and 99348 are left out, because she already decided on them on the Azure page. The report gives the agreement as counts out of 10, and says that 10 drafts are too few for a firm agreement rate.

Second change on 2026-12-25, before any AI grade was read: Manisha reviewed 12 drafts on the Azure page, which asks for a decision and not for the five answers. The report compares her decision (approve, edit or reject) with the AI grader's decision on those of the 12 drafts that the AI graded. It gives counts only. The five questions have no human answers, so the report gives no agreement for them. The 12 drafts are not the random sample of 10, because she took them from the top of the queue.
