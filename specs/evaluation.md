# Evaluation plan: Approach Review Analyst

Freeze this file before Gate 1. Record later changes with a date and a reason.

## Metrics
Recall, precision and F1 for each class, macro F1, calibration error, false alarms per 1,000 approaches, unsupported claims per draft, correct refusals, latency, and cost per review.

## Baselines
Fixed limits for detection. One prompt with no tools for the written review.

## Test cases
60 normal cases, 20 with missing or corrupted sensors, and 20 that the agent should decline.

## Rules
1. Choose models and limits on validation data only.
2. Score the test split once.
3. Report confidence intervals for the main comparison.
4. List failures with examples.
5. Say clearly when a simpler method wins.
