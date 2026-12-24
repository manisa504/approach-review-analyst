# Approach Review Analyst: rules for Claude Code

Flags unusual approaches, explains each one with sensor evidence, and waits for a safety analyst to sign off.

## Read first
1. specs/spec.md says what to build and why.
2. specs/plan.md says how to build it on Azure.
3. specs/data.md lists the data and its limits.
4. specs/tasks.md lists the gates in order.
5. architecture/approach.drawio holds the system, decision and delivery diagrams.

## Way of working
1. The specification comes first. If code and specification disagree, stop and ask which one is right.
2. Work on one gate at a time. Write reports/gateN.md and reports/gateN.json, commit locally, then stop and wait for the word GO.
3. Write a failing test for each requirement before the code. Name the requirement in the test, for example test_fr_03.
4. Freeze metrics and splits in specs/evaluation.md before training. Use the test split once.
5. Never invent a result, a user, a quote or a source. Leave a gap visible and say what is missing.
6. Publish failures and negative results next to the good ones.
7. Python code calculates every number. A language model only extracts, proposes or explains.
8. If a fact about a dataset or a cloud service is uncertain, check the official page. Do not guess column names or model names.

## Safety and accounts
1. Never commit raw data, secrets, .env files or account numbers.
2. Before any push, run "gh auth status" and confirm that the account is manisa504. Stop if it is not.
3. Ask before creating a paid resource, deploying, pushing or publishing.
4. Create the budget alert before any other cloud resource.
5. Use only public data. Use no employer data, code, names or methods.
6. This is a research demo and not an operational aviation tool. Say so in the README, the demo and the video page.

## Writing
Use complete sentences and plain words. Do not use marketing language. State limits near the result that they affect.
