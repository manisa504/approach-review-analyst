"""Checks that keep the project honest from the first commit."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_spec_has_requirements_and_criteria():
    text = (ROOT / "specs" / "spec.md").read_text()
    assert re.search(r"^FR 01\.", text, re.M) and re.search(r"^AC 01\.", text, re.M)


def test_every_fact_with_a_value_has_a_source():
    for name, fact in json.loads((ROOT / "reports" / "facts.json").read_text()).items():
        if fact["value"] is not None:
            assert fact["source"] and (ROOT / fact["source"]).exists(), name


def test_every_number_in_the_video_script_is_a_known_fact():
    facts = json.loads((ROOT / "reports" / "facts.json").read_text())
    script = (ROOT / "video" / "script.json").read_text()
    assert set(re.findall(r"\{\{(\w+)\}\}", script)) <= set(facts)


def test_demo_has_no_secret():
    for path in (ROOT / "demo").rglob("*"):
        if path.is_file() and "node_modules" not in path.parts:
            assert not re.search(r"api[_-]?key\s*[=:]", path.read_text(errors="ignore"), re.I), path
