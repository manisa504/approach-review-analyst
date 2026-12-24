# Claude Code prompts

## Start

```text
You are building "Approach Review Analyst", a public portfolio project by Manisha Shah.

Flags risky landings, explains each one with sensor evidence, and waits for a safety analyst to sign off.

Read CLAUDE.md first, then every file in specs, then architecture/approach.drawio. These files are the source of truth.

Before writing any code:
1. Tell me in ten lines or fewer what you will build, which services on Azure you will use, and what could make this project fail.
2. List any requirement that is unclear, that conflicts with another one, or that cannot be tested. Propose the fix. Wait for my answer.
3. After I approve, update specs/spec.md and mark it approved with today's date.

Then start Gate 0: Data audit.
1. Write download steps and checksums in specs/data.md.
2. Read the NASA documentation PDF and record variable names, units and label definitions.
3. Report class counts, missing values, duplicates and metadata fields.
4. Test whether simple limits reproduce the labels.
5. Choose the split by date or airport if the metadata allows it, and explain the choice.

Known risk: The labels may come from fixed limits on the same variables. If the audit shows that, a high model score only means the model relearned those limits. The story should then lead with trustworthy explanations.

Gate 0 passes when: reports/gate0.json exists and the label question has a written answer.

Write reports/gate0.md and reports/gate0.json, commit locally, show me the results, and stop. Do not start Gate 1 until I say GO. Do not create a cloud resource, push, or deploy in this gate.
```

## Gate 1: Detector

```text
GO for Gate 1: Detector.

Read CLAUDE.md, specs/spec.md and the Gate 1 section of specs/tasks.md again. Then complete these tasks in order:
1. Build the fixed limit baseline.
2. Train logistic regression on summary features, then LightGBM.
3. Calibrate probabilities on the validation split.
4. Score the test split once and freeze the result.

Write the tests first. This gate passes when: All three detectors have scores on the same test split, with confidence intervals.

Write reports/gate1.md and reports/gate1.json. Include what failed. Show me the results and stop.
```

## Gate 2: MCP server

```text
GO for Gate 2: MCP server.

Read CLAUDE.md, specs/spec.md and the Gate 2 section of specs/tasks.md again. Then complete these tasks in order:
1. Build the four read only tools with the Python MCP SDK.
2. Validate inputs, cap result sizes and log each call.
3. Load ASRS reports into Azure AI Search.
4. Write contract tests for normal, empty and invalid input.

Write the tests first. This gate passes when: All contract tests pass and no tool can write data.

Write reports/gate2.md and reports/gate2.json. Include what failed. Show me the results and stop.
```

## Gate 3: Review agent

```text
GO for Gate 3: Review agent.

Read CLAUDE.md, specs/spec.md and the Gate 3 section of specs/tasks.md again. Then complete these tasks in order:
1. Define a structured output schema with a citation for each claim.
2. Build the agent on Azure OpenAI with the MCP tools.
3. Build the number checker and allow one retry.
4. Add the refusal path.

Write the tests first. This gate passes when: The checker blocks every draft in a planted set of 20 wrong numbers.

Write reports/gate3.md and reports/gate3.json. Include what failed. Show me the results and stop.
```

## Gate 4: Agent evaluation

```text
GO for Gate 4: Agent evaluation.

Read CLAUDE.md, specs/spec.md and the Gate 4 section of specs/tasks.md again. Then complete these tasks in order:
1. Build the 100 test cases.
2. Run one prompt with no tools, then the full agent.
3. Manisha grades 50 drafts by hand.
4. Publish failures with examples.

Write the tests first. This gate passes when: The comparison table and the failure list are committed.

Write reports/gate4.md and reports/gate4.json. Include what failed. Show me the results and stop.
```

## Gate 5: Azure deployment

```text
GO for Gate 5: Azure deployment.

Read CLAUDE.md, specs/spec.md and the Gate 5 section of specs/tasks.md again. Then complete these tasks in order:
1. Write Bicep for every resource, with managed identity and no stored keys.
2. Add Entra ID sign in and Application Insights.
3. Run live checks and save the evidence.
4. Provide one teardown command and run it after capture.

Write the tests first. This gate passes when: Live checks pass, evidence is saved, and teardown is confirmed.

Write reports/gate5.md and reports/gate5.json. Include what failed. Show me the results and stop.
```

## Gate 6: Public demo on Vercel

```text
GO for Gate 6: Public demo on Vercel.

Read CLAUDE.md, specs/spec.md and the Gate 6 section of specs/tasks.md again. Then complete these tasks in order:
1. Replace the starter in demo with a finished sandbox app that matches specs/demo.md.
2. Use stored results only. The demo makes no cloud or model calls and holds no secrets.
3. Test it at phone width and by keyboard.
4. Ask Manisha before running the production deploy.
5. Record the live URL in README.md.

Write the tests first. This gate passes when: The Vercel URL opens in a private window with no login and no console errors.

Write reports/gate6.md and reports/gate6.json. Include what failed. Show me the results and stop.
```

## Gate 7: GitHub Pages story

```text
GO for Gate 7: GitHub Pages story.

Read CLAUDE.md, specs/spec.md and the Gate 7 section of specs/tasks.md again. Then complete these tasks in order:
1. Replace the starter in site with the project story from specs/showcase.md.
2. Lead with the user's problem, then the main result, then the three diagrams.
3. Link to the Vercel demo and the repository.
4. Publish through .github/workflows/pages.yml.

Write the tests first. This gate passes when: The Pages URL opens in a private window and every link works.

Write reports/gate7.md and reports/gate7.json. Include what failed. Show me the results and stop.
```

## Gate 8: One minute video

```text
GO for Gate 8: One minute video.

Read CLAUDE.md, specs/spec.md and the Gate 8 section of specs/tasks.md again. Then complete these tasks in order:
1. Copy measured results into reports/facts.json with a source file for each.
2. Run the installed brag skill with video/BRAG_BRIEF.md.
3. Run video/narrate.py to make the ElevenLabs voice and captions.
4. Check that the video runs 55 to 62 seconds and view five frames.
5. Embed the MP4 on the Pages site.

Write the tests first. This gate passes when: Every number in the video matches reports/facts.json, and captions are readable.

Write reports/gate8.md and reports/gate8.json. Include what failed. Show me the results and stop.
```
