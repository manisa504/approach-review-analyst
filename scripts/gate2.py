"""Measure the MCP server over its real connection and write reports/gate2.json. It uses validation rows only."""
import asyncio
import json
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from mcp import Client, StdioServerParameters

from approach_review import audit, detector, evidence

QUERIES = ["flaps extended late on final approach", "high airspeed unstabilized approach continued to landing",
           "above glideslope steep descent high on approach", "tailwind on final", "go around after unstable approach"]
files = lambda: {str(p): audit.sha256(p) for d in ("raw", "prepared") for p in sorted((audit.ROOT / "data" / d).iterdir())}


async def measure():
    rows = np.random.default_rng(0).choice(detector.rows()["validation"], 50, replace=False)
    data, seen, wrong, checked = np.load(audit.WINDOWS, mmap_mode="r"), defaultdict(list), 0, 0
    async with Client(StdioServerParameters(command="bash", args=[str(audit.ROOT / "scripts" / "mcp.sh")])) as client:
        async def call(tool, **arguments):
            start = time.perf_counter()
            r = await client.call_tool(tool, arguments)
            seen[tool].append((1000 * (time.perf_counter() - start), len(json.dumps(r.structured_content)), r.is_error))
            return r.structured_content
        await call("get_approach_summary", approach_id=0)
        await call("search_similar_reports", query=QUERIES[0])
        first = {t: round(v[0][0]) for t, v in seen.items()}
        seen.clear()
        for i in map(int, rows):
            await call("get_approach_summary", approach_id=i)
            for v in evidence.WATCHED:
                if v in evidence.COMPARED:
                    await call("compare_to_normal", approach_id=i, variable=v)
                s = await call("get_sensor_evidence", approach_id=i, variable=v, start_second=100, end_second=159)
                for x in s["values"]:
                    checked += 1
                    wrong += abs(x["value"] - data[i, x["second"], audit.VARIABLES.index(v)]) > 0.00051
        for q in QUERIES:
            await call("search_similar_reports", query=q, limit=5)
    return {"first_call_milliseconds": first, "sensor_values_checked": checked, "sensor_values_wrong": int(wrong),
            "tools": {t: {"calls": len(v), "errors": sum(e for *_, e in v),
                          "median_milliseconds": round(float(np.median([m for m, *_ in v])), 1),
                          "slowest_milliseconds": round(max(m for m, *_ in v), 1),
                          "largest_result_characters": max(n for _, n, _ in v)} for t, v in seen.items()}}


if __name__ == "__main__":
    before = files()
    result = {"gate": 2, "cloud_services": 0, "asrs_reports": len(evidence.reports()),
              "normal_range_rows": int(np.load(evidence.NORMAL)["rows"]), **asyncio.run(measure())}
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, "-m", "pytest", "-q", "--junitxml", f"{d}/t.xml"], cwd=audit.ROOT, check=False)
        cases = list(ET.parse(Path(d) / "t.xml").iter("testcase"))
    bad = [c for c in cases if c.find("failure") is not None or c.find("error") is not None]
    gate2 = [c for c in cases if c.get("classname").endswith("test_gate2")]
    result |= {"tests": {"all": len(cases), "gate2": len(gate2), "failed": len(bad),
                         "skipped": sum(c.find("skipped") is not None for c in cases)},
               "data_files_checked": len(before), "data_files_unchanged": files() == before}
    (audit.ROOT / "reports" / "gate2.json").write_text(json.dumps(result, indent=2) + "\n")
