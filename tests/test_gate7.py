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
    order = ["still has to find out why", "3 of 56", "img/diagrams/decisions.png", "img/diagrams/system.png", "img/diagrams/delivery.png", "What the system had to do",
             "simpler methods", "Three design decisions", "What did not work", "Data credits"]
    places = [HTML.index(s) for s in order]
    assert places == sorted(places)
    assert "not an operational aviation tool" in TEXT and "do not endorse" in TEXT


def test_t703_links_and_images():
    assert "https://approach-review-analyst.vercel.app" in HTML
    assert "https://github.com/manisa504/approach-review-analyst" in HTML
    for name in re.findall(r'(?:src|href|poster)="((?!https:|#)[^"]+)"', HTML) + re.findall(r"url\((fonts/[^)]+)\)", HTML):
        assert (ROOT / "site" / name).is_file()


def test_t704_dots_and_counts_match_the_audit():
    counts = json.loads((ROOT / "reports" / "gate0.json").read_text())["class_counts"]
    order = [counts[k] for k in ("nominal", "speed_high", "path_high", "flaps_late")]
    assert f"counts=[{','.join(map(str, order))}]" in HTML and f"Uint8Array({sum(order)})" in HTML
    for name, n in zip(("Normal", "Speed high", "Path high", "Flaps late"), order):
        assert f"{name}, {n:,}" in TEXT


def test_t704_every_diagram_is_in_the_drawio_file_and_on_both_pages():
    names = re.findall(r'<diagram id="(\w+)"', (ROOT / "architecture" / "approach.drawio").read_text())
    readme = (ROOT / "README.md").read_text()
    assert len(names) == 9 and all(f"img/diagrams/{n}.png" in HTML and f"site/img/diagrams/{n}.png" in readme for n in names)


def test_t704_every_requirement_is_reported():
    spec = set(re.findall(r"FR \d\d", (ROOT / "specs" / "spec.md").read_text()))
    readme = (ROOT / "README.md").read_text()
    assert spec and all(r in TEXT and r in readme for r in spec)


def test_t704_generated_pictures_are_labeled():
    assert HTML.count("AI generated picture") == len(set(re.findall(r"img/(art-\w+)\.jpg", HTML))) and "footage is AI generated" in TEXT


def test_t705_readme_results_match_the_reports():
    readme = (ROOT / "README.md").read_text()
    for run in (G4["agent"], G4["baseline"], G4["second_run_after_the_repair"]):
        assert "{count} of {of}".format(**run["delivered_drafts_with_a_wrong_number"]) in readme
    for d in G1["detectors"].values():
        assert f"{d['macro_f1']:.3f}" in readme
    assert "not an operational aviation tool" in readme and "do not endorse" in readme
    for name in re.findall(r'(?:src|href)="((?!https:|#)[^"]+)"|\]\(((?!https:|#)[^)]+)\)', readme):
        assert (ROOT / (name[0] or name[1])).exists(), name
