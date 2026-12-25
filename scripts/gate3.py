"""Draft 12 validation approaches, plant 20 wrong numbers, check the search, and write reports/gate3.json.

Drafts stay in logs/drafts, which Git ignores. A saved draft is reused, so a second run makes no model call.
"""
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import joblib
import numpy as np

from approach_review import agent, audit, checker, detector, evidence

DRAFTS = audit.ROOT / "logs" / "drafts"


def limit():
    """Apply rule 2 of the Gate 3 rules to the validation rows."""
    r = detector.rows()["validation"]
    truth = audit.load_meta().label.to_numpy()[r]
    model = joblib.load(detector.MODELS)["models"][json.loads(detector.FROZEN.read_text())["chosen_detector"]]
    p = model.proba(detector.table()[0].loc[r])
    guess, top = (p * model.weight).argmax(1), p.max(1)
    for step in range(50, 100):
        kept = (guess > 0) & (top >= step / 100)
        if (truth[kept] == guess[kept]).mean() >= 0.95:
            break
    out = {"limit": step / 100, "flagged": int((guess > 0).sum()), "flagged_kept": int(kept.sum()),
           "share_with_nasa_label": float((truth[kept] == guess[kept]).mean()),
           "nominal_refused": int(((guess == 0) & (top < step / 100)).sum()), "nominal": int((guess == 0).sum())}
    assert out["limit"] == agent.LIMIT
    return out, r, guess


def pick(rows, guess):
    """Three random approaches for each detector class that are not refused, chosen before any draft."""
    rng, out = np.random.default_rng(0), []
    for c in audit.CLASSES:
        options = rng.permutation(rows[guess == c])
        out += [int(i) for i in options if not agent.refusal(evidence.summary(int(i)))][:3] if len(options) < 2000 else \
               [int(i) for i in options[:50] if not agent.refusal(evidence.summary(int(i)))][:3]
    return out


def draft(i):
    path = DRAFTS / f"{i}.json"
    if not path.exists():
        path.write_text(json.dumps(agent.review(i), indent=2))
    return json.loads(path.read_text())


def search_check():
    r = evidence.reports()
    picks, ranks = np.random.default_rng(0).choice(len(r), 500, replace=False), []
    for i in picks:
        found = [x["report_number"] for x in evidence.search(r.synopsis.iloc[i][:300], 5, narrative_only=True)["reports"]]
        ranks.append(found.index(r.index[i]) + 1 if r.index[i] in found else 0)
    ranks = np.array(ranks)
    return {"questions": len(ranks), "first": float((ranks == 1).mean()), "in_first_5": float((ranks > 0).mean())}


def tests():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, "-m", "pytest", "-q", "--junitxml", f"{d}/t.xml"], cwd=audit.ROOT, check=False)
        cases = list(ET.parse(Path(d) / "t.xml").iter("testcase"))
    return {"all": len(cases), "gate3": sum(c.get("classname").endswith("test_gate3") for c in cases),
            "failed": sum(c.find("failure") is not None or c.find("error") is not None for c in cases),
            "skipped": sum(c.find("skipped") is not None for c in cases)}


if __name__ == "__main__":
    DRAFTS.mkdir(parents=True, exist_ok=True)
    rule, rows, guess = limit()
    ids = pick(rows, guess)
    with ThreadPoolExecutor(3) as pool:
        reviews = list(pool.map(draft, ids))
    attempts = [a for r in reviews for a in r["attempts"]]
    passed = [r for r in reviews if r["status"] == "waiting for analyst"]
    planted = []
    for k in range(10):
        r = passed[k % len(passed)]
        found = set(r["attempts"][-1]["found"])
        for p in checker.plant(r["draft"], 2, seed=2 * k):
            planted.append({"approach_id": r["approach_id"], "kind": p["kind"], "written": p["old"], "changed_to": p["new"],
                            "blocked": bool(checker.check(p["draft"], r["approach_id"], found))})
    result = {"gate": 3, "model": agent.MODEL, "refusal_rule": rule, "approaches": ids,
              "status": dict(Counter(r["status"] for r in reviews)),
              "passed_first_time": sum(len(r["attempts"]) == 1 for r in passed),
              "claims": sum(len(r["draft"]["claims"]) for r in passed),
              "numbers_checked": sum(len(c["numbers"]) for r in passed for c in r["draft"]["claims"]),
              "report_claims": sum(c["kind"] == "report" for r in passed for c in r["draft"]["claims"]),
              "blocked_problems": [{"approach_id": r["approach_id"], "attempt": k + 1, "problems": a["problems"]}
                                   for r in reviews for k, a in enumerate(r["attempts"]) if a["problems"]],
              "median_seconds_per_attempt": float(np.median([a["seconds"] for a in attempts])),
              "median_list_price_usd_per_attempt": round(float(np.median([a["list_price_usd"] for a in attempts])), 4),
              "total_list_price_usd": round(sum(a["list_price_usd"] for a in attempts), 2),
              "planted": {"count": len(planted), "blocked": sum(p["blocked"] for p in planted), "changes": planted},
              "unchanged_drafts_that_pass": sum(not checker.check(r["draft"], r["approach_id"], set(r["attempts"][-1]["found"]))
                                                for r in passed),
              "search_check": search_check(), "tests": tests()}
    (audit.ROOT / "reports" / "gate3.json").write_text(json.dumps(result, indent=2) + "\n")
