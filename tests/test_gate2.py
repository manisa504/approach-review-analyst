"""Gate 2 contract tests. They call the MCP server the way an agent does, on the real NASA files."""
import asyncio
import json

import numpy as np
import pytest
from mcp import Client, StdioServerParameters

from approach_review import audit, evidence

pytestmark = pytest.mark.skipif(not (evidence.NORMAL.exists() and evidence.ASRS.exists()),
                                reason="NASA files are not prepared")
TOOLS = {"get_approach_summary", "get_sensor_evidence", "compare_to_normal", "search_similar_reports"}


def ask(tool, server=None, **arguments):
    from approach_review.server import server as local

    async def go():
        async with Client(server or local) as client:
            return await client.call_tool(tool, arguments)
    return asyncio.run(go())


def data(tool, **arguments):
    result = ask(tool, **arguments)
    assert not result.is_error, result.content
    return result.structured_content


def test_fr_02_only_four_read_only_tools_exist():
    from approach_review.server import server

    async def go():
        async with Client(server) as client:
            return (await client.list_tools()).tools
    tools = asyncio.run(go())
    assert {t.name for t in tools} == TOOLS
    assert all(t.annotations.read_only_hint and not t.annotations.destructive_hint for t in tools)


def test_fr_02_calls_leave_every_data_file_unchanged():
    state = lambda: {p: (p.stat().st_mtime_ns, p.stat().st_size) for d in ("raw", "prepared")
                     for p in (audit.ROOT / "data" / d).iterdir()}
    before = state()
    data("get_approach_summary", approach_id=95000)
    data("get_sensor_evidence", approach_id=95000, variable="airspeed", start_second=0, end_second=10)
    data("compare_to_normal", approach_id=95000, variable="airspeed")
    data("search_similar_reports", query="late flaps on approach")
    assert state() == before


def test_fr_01_summary_has_class_probability_and_version_but_not_the_nasa_label():
    s = data("get_approach_summary", approach_id=95000)
    assert s["detector"]["class"] in audit.CLASSES.values()
    assert 0 <= s["detector"]["probability"] <= 1 and s["detector"]["model_version"]
    assert "label" not in json.dumps(s).lower()


def test_fr_03_sensor_values_match_the_file_and_carry_a_citation():
    s = data("get_sensor_evidence", approach_id=95000, variable="airspeed", start_second=50, end_second=55)
    raw = np.load(audit.WINDOWS, mmap_mode="r")[95000, 50:56, 4]
    assert [v["value"] for v in s["values"]] == pytest.approx(raw.tolist(), abs=0.005)
    assert s["values"][0]["citation"] == "sensor:95000:airspeed:50"


def test_fr_02_normal_range_is_the_5th_to_95th_percentile_of_nominal_training_rows():
    from approach_review import detector
    meta, rows = audit.load_meta(), detector.rows()["training"]
    nominal = rows[meta.label.to_numpy()[rows] == 0]
    values = np.array([w[80] for w in np.load(audit.WINDOWS, mmap_mode="r")[nominal[::1], :, 4]])
    c = data("compare_to_normal", approach_id=95000, variable="airspeed")
    at = next(v for v in c["profile"] if v["second"] == 80)
    assert [at["normal_low"], at["normal_high"]] == pytest.approx(np.percentile(values, [5, 95]).tolist(), abs=0.01)


def test_fr_02_search_returns_real_reports_marked_as_unverified():
    s = data("search_similar_reports", query="unstable approach high airspeed go around", limit=3)
    known = set(evidence.reports().index)
    assert len(s["reports"]) == 3 and "not verified" in s["notice"]
    for r in s["reports"]:
        assert r["report_number"] in known and r["citation"] == f"asrs:{r['report_number']}"
        assert len(r["excerpt"]) <= evidence.EXCERPT


def test_fr_05_search_with_no_match_returns_an_empty_list():
    assert data("search_similar_reports", query="zzqx vvkp wwjq")["reports"] == []


def test_fr_05_frozen_sensor_is_reported():
    glide = np.load(audit.WINDOWS, mmap_mode="r")
    from approach_review import detector
    table, _ = detector.table()
    frozen = int(np.flatnonzero(table.glideslope_std == 0)[0])
    assert np.ptp(glide[frozen, :, 9]) == 0
    assert "glideslope" in data("get_approach_summary", approach_id=frozen)["frozen_sensors"]


@pytest.mark.parametrize("tool, arguments, words", [
    ("get_approach_summary", {"approach_id": -1}, "approach_id"),
    ("get_approach_summary", {"approach_id": 99837}, "approach_id"),
    ("get_approach_summary", {"approach_id": "abc"}, "approach_id"),
    ("get_approach_summary", {}, "approach_id"),
    ("get_sensor_evidence", {"approach_id": 1, "variable": "fuel", "start_second": 0, "end_second": 5}, "variable"),
    ("get_sensor_evidence", {"approach_id": 1, "variable": "airspeed", "start_second": 9, "end_second": 5}, "second"),
    ("get_sensor_evidence", {"approach_id": 1, "variable": "airspeed", "start_second": 0, "end_second": 159}, "60"),
    ("compare_to_normal", {"approach_id": 1, "variable": "true_heading"}, "variable"),
    ("search_similar_reports", {"query": ""}, "query"),
    ("search_similar_reports", {"query": "x" * 301}, "query"),
    ("search_similar_reports", {"query": "flaps", "limit": 50}, "limit"),
])
def test_t202_invalid_input_returns_a_clear_error(tool, arguments, words):
    result = ask(tool, **arguments)
    assert result.is_error and words in result.content[0].text


def test_t202_each_call_is_logged(tmp_path, monkeypatch):
    from approach_review import server
    monkeypatch.setattr(server, "LOG", tmp_path / "calls.jsonl")
    ask("search_similar_reports", query="tailwind")
    ask("get_approach_summary", approach_id=-1)
    lines = [json.loads(line) for line in (tmp_path / "calls.jsonl").read_text().splitlines()]
    assert [(x["tool"], x["ok"]) for x in lines] == [("search_similar_reports", True), ("get_approach_summary", False)]


def test_t201_server_starts_from_the_project_script():
    script = StdioServerParameters(command="bash", args=[str(audit.ROOT / "scripts" / "mcp.sh")])
    result = ask("get_approach_summary", server=script, approach_id=95000)
    assert not result.is_error
