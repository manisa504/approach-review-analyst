"""Gate 3 tests. The drafts here are built from real NASA rows, and no language model runs."""
import copy

import numpy as np
import pytest

from approach_review import agent, audit, checker, detector, evidence

pytestmark = pytest.mark.skipif(not (evidence.NORMAL.exists() and evidence.ASRS.exists()),
                                reason="NASA files are not prepared")
A = 95000


def number(written, citation, field):
    return {"written": written, "citation": citation, "field": field}


@pytest.fixture
def draft():
    c = evidence.compare(A, "airspeed")
    g = c["largest_gap"]
    r = evidence.search("high airspeed unstabilized approach", 1)["reports"][0]
    return {"claims": [
        {"kind": "sensor", "citations": [g["citation"]],
         "text": f"Airspeed was {g['value']:.1f} knots at second {g['second']}, above the normal range of "
                 f"{g['normal_low']:.1f} to {g['normal_high']:.1f} knots.",
         "numbers": [number(f"{g['value']:.1f}", g["citation"], "value"), number(str(g["second"]), g["citation"], "second"),
                     number(f"{g['normal_low']:.1f}", g["citation"], "normal_low"),
                     number(f"{g['normal_high']:.1f}", g["citation"], "normal_high")]},
        {"kind": "sensor", "citations": [c["citation"]],
         "text": f"Airspeed was outside the normal range for {c['seconds_outside_normal']} seconds.",
         "numbers": [number(str(c["seconds_outside_normal"]), c["citation"], "seconds_outside_normal")]},
        {"kind": "report", "citations": [r["citation"]], "text": "A crew reported an unstabilized approach.", "numbers": []}]}


def problems(draft, found=None):
    return checker.check(draft, A, found)


def test_fr_04_correct_draft_passes(draft):
    assert problems(draft) == []


@pytest.mark.parametrize("claim, old, new", [(0, "knots at", "knots and 7 more at"), (1, " seconds.", " seconds, or twice as long."),
                                             (1, "for ", "for twenty or ")])
def test_fr_04_number_without_citation_is_blocked(draft, claim, old, new):
    draft["claims"][claim]["text"] = draft["claims"][claim]["text"].replace(old, new, 1)
    assert problems(draft)


def test_fr_04_wrong_number_is_blocked_even_when_text_and_list_agree(draft):
    n = draft["claims"][0]["numbers"][0]
    wrong = f"{float(n['written']) + 0.1:.1f}"
    draft["claims"][0]["text"] = draft["claims"][0]["text"].replace(n["written"], wrong)
    n["written"] = wrong
    assert problems(draft)


def test_fr_04_number_from_another_approach_is_blocked(draft):
    n = draft["claims"][0]["numbers"][0]
    n["citation"] = n["citation"].replace(str(A), "95001")
    assert problems(draft)


def test_fr_04_wrong_direction_is_blocked(draft):
    draft["claims"][0]["text"] = draft["claims"][0]["text"].replace("above the normal", "below the normal")
    assert problems(draft)


def test_t304_planted_set_of_20_wrong_numbers_is_blocked(draft):
    planted = checker.plant(draft, 20, seed=0)
    assert len(planted) == 20
    assert all(problems(p["draft"]) for p in planted)
    assert problems(draft) == []


def test_fr_03_claim_without_citation_is_blocked(draft):
    draft["claims"][2]["citations"] = []
    assert problems(draft)


def test_fr_03_report_that_does_not_exist_or_was_not_found_is_blocked(draft):
    real = draft["claims"][2]["citations"][0]
    assert problems(draft, {real}) == []
    assert problems(draft, {"asrs:1"})
    draft["claims"][2]["citations"] = ["asrs:1"]
    assert problems(draft)


def test_fr_03_number_in_a_report_claim_must_be_in_the_report(draft):
    c = draft["claims"][2]
    c["text"], c["numbers"] = "A crew reported 98765 feet.", [number("98765", c["citations"][0], "report_text")]
    assert problems(draft)


@pytest.mark.parametrize("claim, text", [(0, "The pilot was too fast."), (0, "The high speed was caused by a tailwind."),
                                         (2, "This was pilot error."), (2, "The crew should have gone around."),
                                         (0, "The approach was unsafe.")])
def test_fr_06_blame_and_cause_are_blocked(draft, claim, text):
    draft["claims"][claim] |= {"text": text, "numbers": []}
    assert any("FR 06" in p for p in problems(draft))


def test_fr_05_frozen_glideslope_is_refused_without_a_model_call(monkeypatch):
    monkeypatch.setattr(agent, "ask", lambda *a, **k: pytest.fail("the model was called"))
    table, _ = detector.table()
    i = int(np.flatnonzero(table.glideslope_std == 0)[0])
    r = agent.review(i)
    assert r["status"] == "insufficient evidence" and "glideslope" in r["reason"]


def test_fr_05_low_probability_is_refused_without_a_model_call(monkeypatch):
    monkeypatch.setattr(agent, "ask", lambda *a, **k: pytest.fail("the model was called"))
    s = evidence.summary(A)
    s["detector"]["probability"] = agent.LIMIT - 0.01
    s["detector"]["probabilities"] = {"speed_high": agent.LIMIT - 0.01}
    monkeypatch.setattr(evidence, "summary", lambda i: s)
    assert agent.review(A)["status"] == "insufficient evidence"


def test_t303_one_retry_then_blocked(draft, monkeypatch):
    bad, calls = copy.deepcopy(draft), []
    bad["claims"][1]["text"] = "Airspeed was outside the normal range for 159 seconds."
    good_id = next(i for i in range(A, A + 500) if not agent.refusal(evidence.summary(i)))
    monkeypatch.setattr(agent, "ask", lambda i, problems=None, previous=None: calls.append(problems) or
                        {"draft": bad, "found": set(), "usage": {}})
    r = agent.review(good_id)
    assert r["status"] == "blocked" and "draft" not in r and len(calls) == 2
    assert calls[0] is None and calls[1]


def test_fr_05_no_similar_report_leaves_the_rest_of_the_draft(draft):
    draft["claims"].pop()
    assert problems(draft) == []


def test_t302_agent_gets_only_the_four_tools():
    c = agent.command("sonnet")
    assert c[c.index("--tools") + 1] == "" and "--strict-mcp-config" in c
    assert set(c[c.index("--allowedTools") + 1].split(",")) == {f"mcp__approach-review__{t}" for t in agent.TOOLS}


def test_t303_retry_keeps_the_reports_found_by_the_first_attempt(draft, monkeypatch):
    bad = copy.deepcopy(draft)
    bad["claims"][1]["text"] = "Airspeed was outside the normal range for 159 seconds."
    cited = draft["claims"][2]["citations"][0]
    answers = iter([{"draft": bad, "found": {cited}, "usage": {}}, {"draft": draft, "found": set(), "usage": {}}])
    monkeypatch.setattr(agent, "ask", lambda *a, **k: next(answers))
    assert agent.review(A)["status"] == "waiting for analyst"


@pytest.mark.parametrize("variable", ["altitude", "total_pressure"])
def test_fr_02_values_that_follow_airport_elevation_have_no_normal_range(variable):
    with pytest.raises(ValueError, match="variable"):
        evidence.compare(A, variable)
    assert checker.source(f"sensor:{A}:{variable}:0", "normal_high", A) is None
