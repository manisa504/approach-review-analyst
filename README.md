# Approach Review Analyst

Flags unusual approaches, explains each one with sensor evidence, and waits for a safety analyst to sign off.

Read the project story: https://manisa504.github.io/approach-review-analyst/

The project story also has a two minute film.

Try the demo: https://approach-review-analyst.vercel.app. It uses synthetic sensor traces.

The results are in the reports folder, with one report for each gate.

A safety analyst has thousands of recorded approaches and a few hours. A dashboard can say that an approach was unusual. It does not say which reading was unusual, how far it was from normal, or whether crews have reported the same situation before. This system answers those three questions and shows its evidence.

## Run it on a Mac
LightGBM needs the OpenMP library. Either run "brew install libomp", or point to the copy that scikit-learn installs:

```
export DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs
uv run python -m approach_review.audit
uv run python -m approach_review.detector train
uv run python -m approach_review.evidence
```

The MCP server runs on your computer and uses no cloud service. Open this folder in Claude Code and approve the server named approach-review.

To review drafts, run "scripts/review.sh" and open http://127.0.0.1:8765. The page reads the queue that "scripts/gate4.py queue" fills.

## License
The code and documents in this repository use the Apache License 2.0. See LICENSE. That license does not cover the NASA approach data or the ASRS reports. NASA lists the approach data license as N/A, so this repository links to the data and does not include it.

## Where to start
Start with specs/spec.md. This is a research demo by Manisha Shah and not an operational aviation tool.
