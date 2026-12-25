"""Gate 8 tests. Every result in the video comes from reports/facts.json, and the captions are readable."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FACTS = json.loads((ROOT / "reports" / "facts.json").read_text())
SCENES = json.loads((ROOT / "video" / "script.json").read_text())
HTML = (ROOT / "video" / "scene.html").read_text()
spec = importlib.util.spec_from_file_location("narrate", ROOT / "video" / "narrate.py")
narrate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(narrate)


def test_t801_facts_match_the_gate_4_report():
    g = json.loads((ROOT / "reports" / "gate4.json").read_text())
    runs = {"first_test": g["agent"], "second_test": g["second_run_after_the_repair"], "single_prompt": g["baseline"]}
    for name, run in runs.items():
        wrong = run["delivered_drafts_with_a_wrong_number"]
        assert (FACTS[f"{name}_wrong_drafts"]["value"], FACTS[f"{name}_drafts"]["value"]) == (wrong["count"], wrong["of"])
    upper = runs["second_test"]["delivered_drafts_with_a_wrong_number"]["interval_95"][1]
    assert FACTS["second_test_upper_limit_percent"]["value"] == round(100 * upper)


def test_t801_script_and_scenes_have_no_typed_result():
    assert not any(re.search(r"\d", re.sub(r"\{\{\w+\}\}", "", s["text"])) for s in SCENES)
    assert not re.search(r"\d+ of \d+|\d+ percent", HTML)


def test_t803_captions_keep_every_word_and_stay_short():
    for scene in SCENES:
        text = narrate.fill(scene["text"], FACTS)
        n = len(text)
        times = {"character_start_times_seconds": [i / 10 for i in range(n)], "character_end_times_seconds": [(i + 1) / 10 for i in range(n)]}
        parts = narrate.lines({"characters": list(text), **times}, 5.0)
        assert " ".join(p[2] for p in parts) == text and max(len(p[2]) for p in parts) <= 65
        assert parts[0][0] == 5.0 and all(a[1] <= b[0] for a, b in zip(parts, parts[1:]))


def test_t804_generated_footage_and_demo_data_are_labeled():
    assert HTML.count("AI generated footage") == 2 and "synthetic data" in HTML
    assert "not an operational aviation tool" in HTML


def test_t801_explainer_numbers_match_the_gate_0_counts():
    text = " ".join(p["text"] for p in json.loads((ROOT / "video" / "explainer.json").read_text()))
    assert re.findall(r"[\d,]*\d", text) == ["100,000", "1", "10"]
    rows = re.search(r"The file has ([\d,]+) windows", (ROOT / "reports" / "gate0.md").read_text()).group(1)
    table = (ROOT / "reports" / "gate0.md").read_text()
    nominal = sum(int(re.search(rf"\| {p} \|[^|]+\|[^|]+\| ([\d,]+)", table).group(1).replace(",", "")) for p in ("Training", "Validation", "Test", "Excluded"))
    total = int(rows.replace(",", ""))
    assert round(total, -3) == 100000 and round((total - nominal) / total, 1) == 0.1


def test_t803_explainer_parts_do_not_overlap():
    parts = json.loads((ROOT / "video" / "explainer.json").read_text())
    assert all(a["at"] < a["until"] <= b["at"] for a, b in zip(parts, parts[1:]))


def test_t805_film_is_on_the_story_page_with_captions():
    page = (ROOT / "site" / "index.html").read_text()
    assert 'src="approach.mp4"' in page and 'src="captions.vtt"' in page and "generated with AI" in page
    captions = (ROOT / "site" / "captions.vtt").read_text()
    assert captions.startswith("WEBVTT") and "3 of 56" in captions and "0 of 55" in captions
