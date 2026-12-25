<a href="https://manisa504.github.io/approach-review-analyst/"><img src="docs/img/page-opening.jpg" width="100%" alt="The opening of the project page. A runway at dusk with the headline: A dashboard can flag an unusual landing approach. The analyst still has to find out why."></a>

# Approach Review Analyst

This project flags unusual aircraft approaches, explains each one with sensor evidence, and waits for a safety analyst to sign off.

**[Read the story](https://manisa504.github.io/approach-review-analyst/)** · **[Watch the two minute film](https://manisa504.github.io/approach-review-analyst/#film)** · **[Try the demo](https://approach-review-analyst.vercel.app)** · **[See the results](reports)**

> This is a research demo by Manisha Shah and not an operational aviation tool.

## The business problem

An airline records its flights. A safety analyst may have thousands of recorded approaches and only a few hours. A dashboard marks one approach as unusual and stops there. The analyst still has three questions:

1. Which reading was unusual?
2. How far was it from normal, and for how long?
3. Have crews reported the same situation before?

An AI can write those answers in seconds. It can also write a wrong number that looks right, and an analyst who trusts it would carry the mistake into the review. This project had to solve both problems.

<img src="docs/img/page-problem.jpg" width="100%" alt="The project page explains the analyst's problem next to an AI generated picture of an analyst at a desk.">

## Watch the film

<a href="https://manisa504.github.io/approach-review-analyst/#film"><img src="docs/img/film-preview.gif" width="100%" alt="A short silent preview of the film. Select it to open the film with sound and captions."></a>

Select the preview to open the film with sound and captions. The first minute explains what an unusual approach is. The second minute shows the project.

## The main result, and its limit

| Measure | Agent, first test | One prompt, no tools | Agent after the repair |
|---|---|---|---|
| Drafts with a wrong number | 3 of 56 | 2 of 56 | 0 of 55 |

The first test failed its goal of zero. The project's own checker had approved a wrong number in 3 drafts, because it shared a rounding error with the tool that supplied the readings. A separate counting script found the mistake. After the repair, new drafts on new approaches had none.

**The limit:** zero in 55 still allows a true error rate of up to about 6 percent. A single AI prompt did about as well on the first test. The results do not show that the full system writes more accurate drafts. They show that each number can be traced to its source.

<img src="docs/img/page-checker.jpg" width="100%" alt="The project page shows the error. The draft said 49 seconds outside the normal range and the recording says 48.">

## The data

NASA published 99,837 recorded approaches by regional jets. Each recording holds 160 seconds of 20 sensor readings, and about 10 percent have an unusual label. The project also uses 3,940 crew reports from the Aviation Safety Reporting System. Those reports are voluntary and unverified.

<img src="docs/img/page-dots.jpg" width="100%" alt="A field of 99,837 dots, one for each recording, and three animations that explain speed high, path high and flaps late.">

NASA's documentation does not say how it assigned the labels. The audit in [reports/gate0.md](reports/gate0.md) checked whether simple limits could reproduce them, and removed one aircraft whose labels look wrong.

## How it works

1. **Find.** A trained detector scores each approach and picks out the unusual ones.
2. **Explain.** An AI agent asks for evidence through four read only tools and writes a draft with a source for each claim.
3. **Check.** Python code compares each number with its source. If the evidence is weak or a sensor is missing, the system refuses and gives the reason.
4. **Decide.** A safety analyst approves, edits or rejects the draft. Nothing is saved before that.

![Decision flow. Python code loads the readings and checks every number. AI models score the approach and write the draft. A safety analyst decides.](site/img/diagrams/decisions.png)

The public demo shows the check at work. It uses synthetic sensor traces.

<a href="https://approach-review-analyst.vercel.app"><img src="site/img/demo.png" width="100%" alt="The demo blocks a draft because one number does not match its reading."></a>

## The architecture

The detector and the checks ran on one computer. The agent called Claude, which is Anthropic's service. Only the review page ran on Azure. It ran for one day and was then deleted.

![System overview. A case moves from a NASA recording through the detector, the evidence server, the agent and the checker to the review page on Azure.](site/img/diagrams/system.png)

### Azure resources

[infra/main.bicep](infra/main.bicep) describes the services. The page used a managed identity, and the registry, the storage account and Application Insights refused stored keys.

![Azure resources. The review page runs in a Container Apps environment and connects to a registry, storage, a managed identity and monitoring.](site/img/diagrams/resources.png)

### Information flow

![Information flow. Numbered arrows show what crosses between the public sources, the computer, Anthropic, Azure and the public sites.](site/img/diagrams/information.png)

### Data lifecycle

![Data lifecycle in six stages: collect, audit, learn, explain, decide, and keep or delete.](site/img/diagrams/lifecycle.png)

<details>
<summary><strong>Four more diagrams: one review in sequence, identity and access, launch and teardown, and delivery</strong></summary>

### One review, step by step

![Sequence diagram of one review, from the sign in to the stored decision.](site/img/diagrams/sequence.png)

### Identity and access

![Identity and access. The analyst and the managed identity each have narrow roles on single resources.](site/img/diagrams/access.png)

### Launch and teardown

![Launch and teardown. The page stays offline until the sign in works, and a script deletes everything afterwards.](site/img/diagrams/launch.png)

### Delivery

![Delivery. Claude Code built one stage at a time and Manisha approved each stage.](site/img/diagrams/delivery.png)

</details>

[architecture/approach.drawio](architecture/approach.drawio) holds all nine diagrams, and [architecture/diagrams.py](architecture/diagrams.py) writes it.

## The technical requirements

The [specification](specs/spec.md) came first. It has eight requirements, and each one has tests.

| Requirement | How it was built | What happened |
|---|---|---|
| **FR 01.** Score every approach with a class and a probability. | LightGBM reads 160 seconds of readings. Three simpler detectors ran on the same data. | The gain over logistic regression is not clear. |
| **FR 02.** Give the AI agent evidence only through tools. | An MCP server offers four read only tools. | The tools work. The report search missed its target. |
| **FR 03.** Cite a source for every claim. | The draft is a list of claims. Each one names a reading or a report number. | The analyst can open the source of each claim. |
| **FR 04.** Block a draft that has a wrong or uncited number. | Python looks up every number again. A failed draft gets one retry. | Missed at first, with 3 of 56. After the repair it was 0 of 55. |
| **FR 05.** Refuse when the evidence is weak. | Code refuses before the AI runs. | All 20 cases with damaged sensor data were refused. |
| **FR 06.** Never blame a pilot or guess at a cause. | A phrase list blocks such wording, and the graders check for it. | Both graders found no blame in 10 of 10 drafts. The list also stops some harmless sentences. |
| **FR 07.** Save nothing without a person. | The page stores the original, the final text, the reviewer and the time. | 12 decisions were stored on Azure. An edit can still add a wrong statement that has no number in it. |
| **FR 08.** Compare an AI grader with a person. | Both used the same written questions. | They agreed on 2 of 10 decisions. The AI grader cannot replace the person. |

## How the problem was approached

1. **Audit before modeling.** The first stage asked whether the labels were only fixed limits in disguise. Fixed limits recover much of them, so the project leads with explanations and not with the detector.
2. **Freeze the test.** The metrics and the split were written down before training. The test period comes after the training period, and it was scored once.
3. **Compare with simple methods.** The detector and the first draft test each ran against simpler methods.
4. **Count errors independently.** The script that counts wrong numbers shares no code with the checker. That is how the shared error was found.
5. **Stop after each stage.** Each of the nine stages ended with a report and waited for approval. The [reports](reports) folder holds them all, including the failures.

### Detector results

These are scores on 12,217 later approaches. A perfect macro F1 is 1.

| Detector | Macro F1 | 95 percent interval | False alarms per 1,000 |
|---|---|---|---|
| Fixed limits | 0.848 | 0.833 to 0.862 | 19.2 |
| Small decision trees | 0.886 | 0.873 to 0.898 | 14.9 |
| Logistic regression | 0.926 | 0.914 to 0.937 | 11.1 |
| LightGBM | 0.934 | 0.923 to 0.944 | 9.2 |

**The limit:** rules on the same readings probably produced NASA's labels. The scores show how well a detector recovers those labels. They do not show that it finds unsafe approaches.

## Three design decisions and what they cost

<img src="docs/img/page-decisions.jpg" width="100%" alt="The project page explains three design decisions over an AI generated picture of a hand holding a pen.">

| Decision | Cost |
|---|---|
| Code checks the numbers, and AI does not. | The checker also stops harmless text. It would have blocked 10 of the 56 drafts from the single prompt. |
| The system refuses when the detector is unsure. | It refused 152 of 1,121 flagged approaches on the validation data. The analyst reviews those without help. |
| Only the review page ran on Azure. | The project does not show the whole system running in the cloud. |

## What did not work

1. **The search for similar crew reports missed its target.** It found the right report in the first five results for 51 percent of 500 test questions. The target was 80 percent.
2. **The AI grader could not replace a person.** It matched the human decision on 2 of 10 drafts. Chance alone would give about 4.4.
3. **The human check was small.** The plan was 50 graded drafts. One person graded 10, and that person built the project.
4. **The first Azure launch had a security fault.** The page was online for a short time before the sign in was active, and a test request read the queue. No decision had been stored yet. The launch script now keeps the page offline until the sign in works.

## Run it on a Mac

You need [uv](https://docs.astral.sh/uv/). The repository does not contain the NASA or ASRS data, and [specs/data.md](specs/data.md) says where to get both. LightGBM also needs the OpenMP library. Either run `brew install libomp`, or point to the copy that scikit-learn installs, as the first line does here:

```bash
export DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs
uv run python -m approach_review.audit
uv run python -m approach_review.detector train
uv run python -m approach_review.evidence
```

The evidence server runs on your computer and uses no cloud service. Open this folder in Claude Code and approve the server named approach-review.

To review drafts, run `scripts/review.sh` and open http://127.0.0.1:8765. The page reads the queue that `scripts/gate4.py queue` fills.

Run the tests with `uv run pytest -q`. Tests that need the data are skipped when it is missing.

| Folder | What it holds |
|---|---|
| [specs](specs) | The specification, the plan, the data notes and the test rules |
| [src/approach_review](src/approach_review) | The audit, the detector, the evidence server, the agent, the checker and the review page |
| [reports](reports) | One report for each stage |
| [infra](infra) | The Azure template and the container file |
| [demo](demo) | The public demo with synthetic data |
| [site](site) | The project page |
| [video](video) | The scripts that made the film |

## License and credits

The code and documents use the Apache License 2.0. See [LICENSE](LICENSE). That license does not cover the NASA approach data or the ASRS reports. NASA lists the approach data license as N/A, so this repository links to the data and does not include it.

The recordings are the [four class approach data on NASA DASHlink](https://c3.ndc.nasa.gov/dashlink/resources/1018/). The crew reports come from the [Aviation Safety Reporting System](https://asrs.arc.nasa.gov/). NASA and the reporting system did not take part in this project and do not endorse it. No employer took part in it either.

The Azure and Microsoft Entra icons belong to Microsoft and appear here under its terms for architecture diagrams. The [Barlow](https://github.com/jpt/barlow) typeface uses the SIL Open Font License. Manisha made the explainer animations in Blender. The aircraft footage and the realistic pictures were generated with AI on Higgsfield, and the film's voice and music with ElevenLabs.
