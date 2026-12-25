"""Gate 6 tests. The demo holds only synthetic traces, and each number in its drafts comes from them."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("demo_cases", ROOT / "scripts" / "demo_cases.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
DATA = json.loads(demo.OUT.read_text())


def source(case, n):
    x, (low, high), s = case["traces"][n["variable"]], DATA["bands"][n["variable"]], n["second"]
    return {"value": lambda: x[s], "low": lambda: low[s], "high": lambda: high[s], "second": lambda: s,
            "count": lambda: sum(v < a or v > b for v, a, b in zip(x, low, high))}[n["field"]]()


def wrong(case, draft):
    return [n for claim in draft for n in claim if isinstance(n, dict) and float(n["written"]) != source(case, n)]


def test_t601_file_is_what_the_script_writes():
    assert DATA == json.loads(json.dumps(demo.cases())) and len(DATA["cases"]) == 6


def test_t601_only_the_planted_number_is_wrong():
    errors = {(c["id"], i): len(wrong(c, a)) for c in DATA["cases"] for i, a in enumerate(c["attempts"])}
    assert errors.pop(("DEMO 4", 0)) == 1 and not any(errors.values())


def test_t601_every_number_in_a_draft_has_a_source():
    texts = [p for c in DATA["cases"] for a in c["attempts"] for claim in a for p in claim if isinstance(p, str)]
    assert {n for t in texts for n in re.findall(r"\d+", t)} == {"160"}


def test_t601_one_case_is_refused_for_a_frozen_sensor():
    refused = [c for c in DATA["cases"] if not c["attempts"]]
    assert len(refused) == 1 and len(set(refused[0]["traces"]["path"])) == 1


def test_t602_demo_makes_no_network_call_and_names_its_data():
    code = "".join(p.read_text() for p in (ROOT / "demo" / "src").glob("*.js*") if p.name != "cases.json")
    assert not re.search(r"fetch\(|XMLHttpRequest|WebSocket|https?://|localStorage", code)
    assert "synthetic sensor traces" in code and "not an operational aviation tool" in code
    assert "connect-src 'none'" in (ROOT / "demo" / "vercel.json").read_text()
