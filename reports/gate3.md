# Gate 3 report: review agent

Date: 2026-12-24. scripts/gate3.py and scripts/search_methods.py measured the numbers. They are in reports/gate3.json and reports/gate3_search.json. Findings from reading the drafts are marked.

This is a research demo and not an operational aviation tool.

## Result
The agent drafts a review of one approach, and Python code checks each number before an analyst can see the draft. Everything ran on one computer with Claude Code and the model claude-sonnet-5-6. No Azure service was used.

1. **The checker blocked 20 of 20 planted wrong numbers.** It passed all 12 drafts without the change. This meets the gate's pass condition.
2. All 12 drafts in the second round passed, 11 of them at the first attempt. They hold 68 claims and 222 checked numbers.
3. **The report search missed its target.** The right report was in the first 5 results for 51 percent of the questions, and the target was 80 percent.
4. All 67 project tests pass, and 24 of them are for this gate.

## How a review works
1. Python code refuses the case when a required sensor is missing or the detector is not sure enough. No language model runs.
2. Claude Code runs with only the four read only tools and returns claims in a fixed format. Each claim has a citation.
3. The checker reads the NASA file and the ASRS export itself, and it compares each number.
4. A blocked draft gets one retry with the list of problems. A second failure blocks the draft for good.

## Planted errors

| Change to one number | Planted | Blocked |
|---|---|---|
| Last digit | 4 | 4 |
| Last digit in the text only | 4 | 4 |
| Sign | 4 | 4 |
| Ten times | 4 | 4 |
| Value of another field | 4 | 4 |

Zero misses in 20 tries still allows a true miss rate of about 14 percent for errors of these kinds.

## Two rounds of drafts
Both rounds used the same 12 validation approaches, 3 for each detector class. The first round exposed two defects, which were then fixed. The second round is therefore not an independent test.

| | Round 1 | Round 2 |
|---|---|---|
| Passed | 8 | 12 |
| Passed at the first attempt | 6 | 11 |
| Blocked | 4 | 0 |

1. The retry forgot the reports that the first attempt had found. All 4 blocked drafts failed the retry only for that reason.
2. Altitude is measured from sea level. An approach to a high airport therefore looked far above normal, although the number was correct. Altitude and total pressure no longer have a normal range.

## Refusals
The limit on the top probability is 0.76. The rule was written before the limit was computed. On validation rows it refuses 152 of 1,121 flagged approaches and 75 of 11,700 nominal ones. Of the flagged approaches that remain, 95.3 percent have NASA's label. These counts leave out sensor refusals, and they are optimistic because the same rows set the limit. An analyst must still see refused approaches, with the reason.

## Search quality
The check uses a report's own synopsis as the question and looks for that report by its narrative. The methods were compared on 500 questions.

| Method | First result | In the first 5 |
|---|---|---|
| Words (used) | 35 percent | 51 percent |
| Meaning, with a small local model | 17 percent | 28 percent |
| Both combined | 29 percent | 48 percent |

1. An early rule required half of the search words and removed many right answers. With that rule, the final check gave 32 percent. Without it, the result is 51 percent on the same 500 questions.
2. Search by meaning was worse with this model, so the project keeps the word search. A larger model was not tested.
3. The check is strict. Many ASRS synopses are short and nearly alike, and another report can be just as useful. Only a person can judge that.

## Time and cost
An attempt took 17 seconds at the median. Claude Code reported a list price of 0.05 US dollars for each attempt, and 1.49 US dollars for both rounds. The runs used the signed in Claude account, so this is a list price and not a bill.

## Limits
1. The checker tests numbers, citations, some words about direction, and blocked phrases. It cannot tell whether a sentence uses a correct number in a misleading way. The altitude problem was found by reading the drafts.
2. The checker cannot tell whether a sentence about an ASRS report is faithful. Claude read the 10 cited reports against the 9 report claims. It found no invented fact, but the draft for approach 93007 leaves out that the crew in its report went around. A person has not checked this.
3. For approach 96981 at Aspen, the draft says that the glide slope does not clearly show the detector's class. The evidence tools cannot explain every flag.
4. The checker and the tools read the same files. Gate 4 needs a separate script to count wrong numbers.

## Open points
1. **No task builds the analyst's review queue.** FR 07 and AC 02 need a place to approve, edit and reject drafts and to store the decision. specs/tasks.md does not name it before the Azure gate.
2. Gate 4 needs Manisha to grade 50 drafts by hand.

## How to repeat this gate
```
export DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs
uv run python -m approach_review.evidence
uv run python -m approach_review.agent 95000
uv run python scripts/gate3.py
```
Saved drafts in logs/drafts are reused. Delete that folder to draft again. A new run gives different wording. It also writes reports/gate3.json without the round 1 results.
