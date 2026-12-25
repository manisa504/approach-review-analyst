# Tasks: Approach Review Analyst

Each gate ends with a report and a stop. Manisha answers GO or explains what to fix.

## Gate 0: Data audit
1. [x] T001 Write download steps and checksums in specs/data.md.
2. [x] T002 Read the NASA documentation PDF and record variable names, units and label definitions.
3. [x] T003 Report class counts, missing values, duplicates and metadata fields.
4. [x] T004 Test whether simple limits reproduce the labels.
5. [x] T005 Choose the split by date or airport if the metadata allows it, and explain the choice.

Pass when: reports/gate0.json exists and the label question has a written answer.

## Gate 1: Detector
1. [x] T101 Build the fixed limit baseline.
2. [x] T102 Train logistic regression on summary features, then LightGBM.
3. [x] T103 Calibrate probabilities on the validation split.
4. [x] T104 Score the test split once and freeze the result.

Pass when: All three detectors have scores on the same test split, with confidence intervals.

## Gate 2: MCP server
1. [x] T201 Build the four read only tools with the Python MCP SDK.
2. [x] T202 Validate inputs, cap result sizes and log each call.
3. [x] T203 Search the ASRS reports on this computer. This replaces Azure AI Search.
4. [x] T204 Write contract tests for normal, empty and invalid input.

Pass when: All contract tests pass and no tool can write data.

## Gate 3: Review agent
1. [x] T301 Define a structured output schema with a citation for each claim.
2. [x] T302 Build the agent with the MCP tools. Run it on this computer. Record the model that writes the drafts.
3. [x] T303 Build the number checker and allow one retry.
4. [x] T304 Add the refusal path.

Pass when: The checker blocks every draft in a planted set of 20 wrong numbers.

## Gate 4: Agent evaluation
0. [x] T400 Build a local review page where the analyst approves, edits or rejects each draft (FR 07, AC 02).
1. [x] T401 Build the 100 test cases.
2. [x] T402 Run one prompt with no tools, then the full agent.
3. [x] T403 Manisha grades 10 drafts by hand. The first goal was 50.
4. [x] T404 Publish failures with examples.

Pass when: The comparison table and the failure list are committed.

## Gate 5: Azure deployment
0. [x] T500 Agree with Manisha on which Azure services are needed, the region and the budget. Create the budget alert first.
1. [x] T501 Write Bicep for every resource, with managed identity and no stored keys.
2. [x] T502 Add Entra ID sign in and Application Insights.
3. [x] T503 Run live checks and save the evidence.
4. [x] T504 Provide one teardown command and run it after capture.

Pass when: Live checks pass, evidence is saved, and teardown is confirmed.

## Gate 6: Public demo on Vercel
1. [x] T601 Replace the starter in demo with a finished sandbox app that matches specs/demo.md.
2. [x] T602 Use stored results only. The demo makes no cloud or model calls and holds no secrets.
3. [x] T603 Test it at phone width and by keyboard.
4. [x] T604 Ask Manisha before running the production deploy.
5. [x] T605 Record the live URL in README.md.

Pass when: The Vercel URL opens in a private window with no login and no console errors.

## Gate 7: GitHub Pages story
1. [x] T701 Replace the starter in site with the project story from specs/showcase.md.
2. [x] T702 Lead with the user's problem, then the main result, then the three diagrams.
3. [x] T703 Link to the Vercel demo and the repository.
4. [x] T704 Publish through .github/workflows/pages.yml.

Pass when: The Pages URL opens in a private window and every link works.

## Gate 8: One minute video
1. [x] T801 Copy measured results into reports/facts.json with a source file for each.
2. [x] T802 Follow video/BRAG_BRIEF.md directly, because the brag skill was not installed.
3. [x] T803 Run video/narrate.py to make the ElevenLabs voice and captions.
4. [x] T804 Check that the video runs 55 to 62 seconds and view five frames.
5. [ ] T805 Embed the MP4 on the Pages site.

Pass when: Every number in the video matches reports/facts.json, and captions are readable.

