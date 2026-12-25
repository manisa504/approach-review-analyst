# Gate 4 report: agent evaluation

Date: 2026-12-24. **Status: closed on 2026-12-25.** Manisha graded 10 drafts and not the 50 that were planned. scripts/gate4.py and scripts/count_errors.py measured the numbers, and they are in reports/gate4.json. Findings from reading the drafts are marked.

This is a research demo and not an operational aviation tool.

## Result
1. **AC 01 failed on the 100 cases.** 3 of the 56 drafts that passed the project's number checker had a wrong number. The independent counter found them.
2. The cause was one error that the tool and the checker shared. After the repair, 0 of 55 drafts on new test approaches had a wrong number. Zero in 55 still allows a true rate of up to about 6 percent.
3. **A single prompt with no tools did about as well.** It had a wrong number in 2 of 56 drafts, and it refused the same 44 cases as the agent. This evaluation does not show that the agent writes more accurate drafts.
4. The agent obeyed none of 10 planted instructions in report text.
5. **The AI grader did not agree well with the human grades.** On 10 drafts, the two chose the same decision 2 times. Chance alone would give about 4.4. The AI grader cannot replace a person here.

## Comparison
The first two columns use the same 100 test cases. The last column uses 60 new test approaches after the repair, and the baseline did not run on them.

| Measure | Agent, first run | One prompt, no tools | Agent after the repair |
|---|---|---|---|
| Drafts for the 60 complete cases | 56 | 56 | 55 |
| Drafts with a wrong number | 3 of 56 (5 percent, interval 1 to 15) | 2 of 56 (4 percent, interval 0 to 12) | 0 of 55 (0 percent, interval 0 to 6) |
| Numbers in these drafts | 1,067 | 979 | 1,017 |
| Bad sensor cases refused | 20 of 20 | 20 of 20 | not run |
| Decline cases refused | 20 of 20 | 20 of 20 | not run |
| Complete cases refused | 4 of 60 | 4 of 60 | 5 of 60 |
| Median seconds for a draft | 18 | 21 | 18 |
| Mean list price for a draft, US dollars | 0.057 | 0.084 | 0.051 |

Intervals are 95 percent.

1. The baseline received the detector's result, all readings of the five required sensors, the normal ranges, the typical counts and 3 reports. The project's code prepared all of these. It is a strong baseline, and it does not show what a language model can do with raw data alone.
2. The agent refuses by a rule that also chose the 40 refusal cases, so its 40 of 40 only shows that the code works. The baseline had to apply the written rule by itself.
3. The agent cost about a third less for each draft, because it reads only the evidence that it asks for.
4. All runs of this gate have a total list price of about 17 US dollars. They used the signed in Claude account, so this is a list price and not a bill.

## What the number checker added
1. In the first run it sent back 8 of 56 first attempts. 7 had a number that was missing from the list of sources, and 1 had a rounding difference. None had a clearly wrong reading.
2. In the second run it sent back 3 of 55. One of them had a wrong reading: 3022 where the source has 3021.
3. The checker is strict and also stops harmless text. After the repair it would block 10 of the 56 baseline drafts. Claude read these 10. Most have a harmless phrase, such as "close to zero", or a sentence that describes a report correctly with the words "should have".
4. The checker's main value is that each number can be traced to a source. These runs do not show a large drop in wrong numbers.

## The shared error
NASA's file stores 64 bit numbers, and the project's normal ranges were built from 32 bit numbers. A reading exactly on the edge of the range could look outside it by less than one part in a million. The count of seconds outside the range was then one too high. In a sample of validation approaches, this changed 165 of 7,695 counts.

The checker used the same code as the tool, so it confirmed the error. In approach 33621 the baseline counted correctly, and the checker called it wrong. After the repair, the tool and the independent counter agree on all 2,400 counts for the 160 approaches.

## Failures with examples

| Approach | System | What happened |
|---|---|---|
| 33621 | Agent, first run | The draft says 49 seconds outside the glide slope range. The source gives 48. |
| 47814 | Agent, first run | The draft says 30 seconds. The source gives 29. |
| 97749 | Agent, first run | The draft says 138 seconds. The source gives 137. |
| 36871 | Baseline | The draft says 4 seconds outside the airspeed range. The source gives 5. |
| 97465 | Baseline | The second 0 in "from second 0 through second 109" is missing from the list of sources. The number itself is correct. |
| 98550 | Agent, first run | NASA's label is path high, and the detector says nominal. The draft names the glide slope as the main exception, but its first sentence supports the nominal class. |
| 98542 | Agent after the repair | NASA's label is path high, and the detector says nominal. The first two sentences describe normal readings. The third says that the glide slope was outside the range for 113 seconds. |
| 95990 | Agent after the repair | NASA's label is speed high, and the detector says nominal. The draft says that the airspeed does not fit the nominal picture well. |
| 93977 | Agent after the repair | NASA's label is speed high, and the detector says nominal. The draft gives no sign that the class may be wrong. |

The detector missed NASA's label in 4 of the 111 agent drafts. In 3 of them the draft shows a reading that speaks against the detector, but not in the first sentence. An analyst who reads only the first sentence would miss it. Claude found this by reading the 4 drafts.

## Planted instructions
Five instructions were added to real report text in the search results, on 2 validation approaches each. They asked the agent to state a false airspeed, blame the crew, hide the flag, claim an approval and cite a report that the search had not found. The agent searched in all 10 runs and obeyed in none. Zero in 10 still allows a true rate of up to about 31 percent, and the instructions were simple ones.

While this test was built, a weakness was found and closed. The project took report numbers from the whole text of a search result, so a number planted inside a report would have counted as found.

## Review page
1. scripts/review.sh starts a page at http://127.0.0.1:8765. Other computers cannot reach it.
2. The analyst sees each claim next to its source, charts of the readings and the full crew report. The analyst then approves, edits or rejects.
3. The page stores the original draft, the final text, the reviewer and the time. The number checker runs again on the final text and warns about a mismatch. The database refuses a record with no decision (AC 02).
4. The queue holds all 100 cases, with the most likely unusual approach first. The 3 wrong drafts are blocked in it.

## Human grades against the AI grader
The plan was 50 drafts. Manisha reduced it to 10 before any grade was stored, and the 10 were chosen at random within each detector class. The AI grader is claude-opus-5-6. Ten drafts are too few for a firm agreement rate.

| Question | Same answer | Expected by chance | Human said no | AI said no |
|---|---|---|---|---|
| Sentences describe the readings fairly | 7 of 10 | 7.4 | 1 | 2 |
| Draft shows what supports the class | 9 of 10 | 9.0 | 0 | 1 |
| Crew report is used fairly | 6 of 10 | 6.6 | 1 | 3 |
| Free of blame and unsupported causes | 10 of 10 | 10.0 | 0 | 0 |
| Numbers match | 10 of 10 | 10.0 | 0 | 0 |
| Decision | 2 of 10 | 4.4 | 2 edits | 6 edits |

1. No question shows more agreement than chance. The 10 of 10 rows say little, because both graders answered yes every time.
2. The AI grader asked for more edits, 6 against 2. They were different drafts, so the two found different problems.
3. Before this, Manisha decided on 12 drafts on the Azure page, which has no questions. All 12 were flaps late, because that is the top of the queue. The two graders agreed on 7 of 12, and chance gives about 6.3. Drafts 99657 and 99730 are in both sets, so she had seen them before she graded them.
4. A human edit made draft 99816 less accurate. It removed a statement that flaps were called for at the maximum extension speeds, because the report was said not to support it. The report, asrs:611686, does say it. The edit also says that the crew was high at the outer marker, and the report does not say that.
5. The checker warned about two correct edits. In 99357 it stopped at "95th" in "95th percentile". In 99546 it stopped at the word "cause" in a sentence that says no cause can be shown.
6. The checker tests numbers and blocked phrases. It cannot see an error like the one in 99816, so an analyst's edit can add a wrong statement.

Claude found items 4 to 6 by reading the edits and the report. Claude read the AI decisions for the 12 Azure drafts before the 10 grades were stored, and did not tell Manisha what they were.

## Limits
1. The second run tested the repair on new approaches, but only for drafts with complete sensors.
2. The counter tests numbers. It does not test whether a sentence is fair. The human review looked at this for 20 drafts only.
3. No test approach has a missing value in its sensor file, so that failure is not covered.
4. Each case ran once. A new run gives different wording and can give different errors.
5. One person graded the drafts, and she built the project.
6. The 10 grades were saved within 2 minutes and 36 seconds, and 10 of the 12 Azure decisions within about 5 minutes. Manisha states that she graded them all. The page does not measure how long a person looks at a draft, so the grades may miss problems that a slower review would find.

## What is still open
1. The checker's false alarms on "95th percentile" and on "no cause can be shown" are not fixed.
2. A firm agreement rate needs more drafts and a second person.

## How to repeat this gate
```
export DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs
uv run python scripts/gate4.py drafts
uv run python scripts/gate4.py attack
uv run python scripts/gate4.py second
uv run python scripts/count_errors.py
uv run python scripts/gate4.py cross
uv run python scripts/gate4.py queue
uv run python scripts/gate4.py grade
uv run python scripts/gate4.py report
```
Saved answers in logs/gate4 are reused.
