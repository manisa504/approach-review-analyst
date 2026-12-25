"""Gate 7 tests. The story page follows specs/showcase.md, and its results match the report files."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "site" / "index.html").read_text()
TEXT = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", HTML))
G1, G3, G4 = (json.loads((ROOT / "reports" / f"gate{n}.json").read_text()) for n in (1, 3, 4))


def test_t701_draft_results_match_the_reports():
    after = G4["second_run_after_the_repair"]
    runs = [G4["agent"], G4["baseline"], after]
    shares = ["{count} of {of}".format(**r["delivered_drafts_with_a_wrong_number"]) for r in runs]
    row = re.search(r"Drafts with a wrong number(.*?)Median", TEXT).group(1).split()
    assert " ".join(row) == " ".join(shares)
    price = re.search(r"Mean list price for a draft(.*?)The first", TEXT).group(1)
    assert re.findall(r"[\d.]+", price) == [f"{r['mean_list_price_usd_per_draft']:.3f}" for r in runs]
    time = re.search(r"Median time for a draft(.*?)Mean", TEXT).group(1)
    assert [int(n) for n in re.findall(r"\d+", time)] == [int(r["median_seconds_per_draft"] + 0.5) for r in runs]
    assert f"about {after['delivered_drafts_with_a_wrong_number']['interval_95'][1]:.0%}".replace("%", " percent") in TEXT


def test_t701_detector_results_match_the_reports():
    for d in G1["detectors"].values():
        low, high = d["intervals_95"]["macro_f1"]
        assert f"{d['macro_f1']:.3f} {low:.3f} to {high:.3f} {d['false_alarms_per_1000']:.1f}" in re.sub(r" +", " ", TEXT)
    assert f"{G1['test_rows']:,} approaches" in TEXT


def test_t701_other_results_match_the_reports():
    rule, search, hand = G3["refusal_rule"], G3["search_check"], G4["hand_grading"]
    same = hand["ten_graded_drafts"]["decision"]
    assert f"below {rule['limit']}" in TEXT
    assert f"{rule['flagged'] - rule['flagged_kept']} of {rule['flagged']:,} flagged" in TEXT
    assert f"{search['in_first_5']:.0%}".replace("%", " percent") + f" of {search['questions']}" in TEXT
    assert f"{G3['planted']['blocked']} of {G3['planted']['count']} planted" in TEXT
    assert f"grader {same['same']} times" in TEXT and f"about {same['same_expected_by_chance']:.1f}" in TEXT
    assert f"block{'ed'} {G4['baseline']['drafts_that_the_checker_would_block']} of the 56" in TEXT


def test_t702_problem_then_result_then_diagrams():
    order = ["still has to find out why", "3 of 56", "img/decisions.png", "img/system.png", "img/delivery.png",
             "simpler methods", "Three design decisions", "What did not work", "Data credits"]
    places = [HTML.index(s) for s in order]
    assert places == sorted(places)
    assert "not an operational aviation tool" in TEXT and "do not endorse" in TEXT


def test_t703_links_and_images():
    assert "https://approach-review-analyst.vercel.app" in HTML
    assert "https://github.com/manisa504/approach-review-analyst" in HTML
    for name in re.findall(r'(?:src|href)="((?!https:)[^"]+)"', HTML):
        assert (ROOT / "site" / name).is_file()
