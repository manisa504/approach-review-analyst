# Gate 0 report: data audit

Date: 2026-12-24. Corrected the same day during Gate 1, after faulty labels were found. Every number comes from reports/gate0.json, which "uv run python -m approach_review.audit" rebuilds from the NASA files.

This is a research demo and not an operational aviation tool.

## The label question
Do simple limits on the recorded variables reproduce the labels? **They do for flaps late. They do not for speed high or path high.**

| Class | Training rows | F1, one limit | F1, small tree | Tree precision | Tree recall | Simple limits reproduce it |
|---|---|---|---|---|---|---|
| Speed high | 3,454 | 0.56 | 0.65 | 61.8% | 68.8% | No |
| Path high | 1,583 | 0.65 | 0.66 | 81.1% | 56.0% | No |
| Flaps late | 634 | 0.94 | 0.98 | 97.5% | 99.2% | Yes |

The method used training rows only, without aircraft 657, with five folds grouped by month. Each score is on months that the rule did not see. The scale was fixed before the run: 0.95 or more is yes, 0.80 to 0.95 is partly, and below 0.80 is no.

### What this means
1. A high score for flaps late only shows that a model relearned a flap rule. The project must not present that score as an achievement.
2. A "no" does not mean that experts judged speed and path by hand. The dataset's authors say in a paper on a smaller set from the same source that experts "derive threshold-based rules" (https://ntrs.nasa.gov/citations/20205009941). The simple limits tried here do not recover those rules.
3. The authors also say that a speed anomaly is a deviation from the target landing airspeed (https://www.mdpi.com/2226-4310/9/8/437). The file has no target airspeed. That may explain part of the gap, but this audit did not prove it.
4. The project story should lead with trustworthy explanations, as the specification says.

### Extra look after the result
This check was made after the scores above were known, so it is a clue and not a result. Limits work best about 1,000 ft above the altitude at the end of the window. There, the best airspeed limit is 136 knots with an F1 of 0.73, and the best glide slope limit is 0.21 with an F1 of 0.65. The Gate 1 fixed limit baseline should include limits at a set height.

## Faulty labels, found during Gate 1
Aircraft 657 has 2,036 approaches in 2001 and 2002, and all 2,036 are labeled speed high. No other aircraft goes above 6.2% in those years. Its median speed at 1,000 ft in those rows is 125 knots. The median is 141 knots for speed high rows of other aircraft and 124 knots for their nominal rows. The labels are therefore probably wrong. NASA does not mention this.

The first version of this report missed the fault. All 2,527 rows of this aircraft are now left out of training and validation. The test period has none. The answers in the table above did not change. The speed high F1 with one limit moved from 0.48 to 0.56.

## Copied recordings and wrong dates
97 pairs of windows are identical in all 3,200 values. In 91 pairs, one copy is dated 2009 or 2010 and the other is dated 7 or 8 years earlier. One date in each of those pairs must be wrong, so the dates in 2009 and 2010 cannot be trusted.

The approved plan kept those 1,133 rows as a later period check. That check is removed, because it would have tested on copies of training rows. No identical pair crosses training, validation and test. 4 pairs remain inside training and 2 inside test. Gate 1 should keep one row from each.

## Split
The split uses the date in the flight record, so testing follows training in time.

| Part | Period | Rows | Nominal | Speed high | Path high | Flaps late |
|---|---|---|---|---|---|---|
| Training | 2001-01 to 2003-03 | 73,413 | 65,514 | 5,680 | 1,584 | 635 |
| Validation | 2003-04 to 2003-09 | 13,066 | 11,877 | 726 | 329 | 134 |
| Test | 2003-10 to 2004-09 | 12,219 | 11,228 | 545 | 267 | 179 |
| Excluded | Dated 1998, 2009 or 2010 | 1,139 | 1,044 | 62 | 27 | 6 |

These counts come before the faulty aircraft and the later copies are removed. specs/evaluation.md has the final counts.

The metadata would also allow a split by airport. Date is the better choice because a real system scores future flights. The same aircraft appear in training and test, so this split does not show how a detector works on a new aircraft.

## Data quality
1. The file has 99,837 windows of 160 seconds and 20 variables. Its labels match the metadata CSV.
2. There are 0 missing values, 0 blank metadata fields and 0 repeated flight records.
3. A missing sensor shows up as a frozen signal. Glide slope does not change at all in 412 windows, and flap position does not change in 29. A frozen flap position can also be normal.
4. Altitude jumps by more than 500 ft in one second in 43 windows. Total pressure falls as low as -9 millibar, which is impossible.
5. Flap position runs up to 3,766, so it holds raw sensor counts and not degrees. Aileron position is centered far from zero, between 42 and 125. The PDF does not explain either scale.
6. True heading goes beyond 180 degrees in 12,204 windows. This looks like a difference in encoding.
7. The metadata has 35 aircraft numbers and 97 arrival airports. The aircraft number is read from the flight record, and NASA does not document that format.

## What failed or is missing
1. NASA's server did not respond, so the files came from the Internet Archive. NASA publishes no checksum to compare against.
2. NASA does not publish the limits behind the labels, or the date of the wrong clock settings.
3. The bounds for impossible values were chosen for this audit.
4. No cloud resource was created, and nothing was pushed or deployed.

## Decision
Manisha approved Gate 0 with GO on 2026-12-24. The faulty labels were found after that approval.
