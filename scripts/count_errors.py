"""Count wrong numbers in the Gate 4 drafts, for AC 01.

This script imports nothing from the project. It reads the NASA zip file, the NASA metadata and the ASRS export itself,
and it computes the normal ranges again. Its only link to the project is the format of the drafts.
"""
import collections
import csv
import datetime
import hashlib
import json
import pathlib
import re
import zipfile

import numpy

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, RUNS = ROOT / "data" / "raw", ROOT / "logs" / "gate4"
# Column order in NASA's documentation PDF.
COLUMNS = ("aileron_left aileron_right angle_of_attack altitude airspeed selected_course drift_angle elevator_left flap_position "
           "glideslope selected_heading localizer core_speed total_pressure pitch roll rudder true_heading vertical_acceleration "
           "wind_speed").split()
NO_RANGE = {"altitude", "total_pressure", "selected_course", "selected_heading", "true_heading"}
DIGITS = re.compile(r"(?:(?<=[\s(])|^)[-\u2212](?=\d)[\d,]*\d(?:\.\d+)?|\d[\d,]*(?:\.\d+)?")
WORDS = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|[a-z]+teen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty|"
                   r"hundreds?|thousands?|dozens?|twice|double|triple)\b", re.I)


def plain(token):
    return token.replace("\u2212", "-").replace(",", "")


def agrees(token, truth):
    """The token may be rounded from the recorded value, or from that value at 3 decimals, which is what the drafts were given."""
    truths = truth if isinstance(truth, tuple) else (truth,)
    decimals = len(plain(token).split(".")[1]) if "." in token else 0
    return any(abs(float(plain(token)) - t) <= 0.5 / 10 ** decimals + 1e-6 for v in truths for t in (v, round(v, 3)))


def wrong_numbers(draft, facts):
    """List numbers with a wrong value and numbers with no valid source. facts(citation) gives a source's numbers, or None."""
    out = []
    for i, claim in enumerate(draft["claims"], 1):
        good = collections.Counter()
        for n in claim["numbers"]:
            source = facts(n["citation"]) if n["citation"] in claim["citations"] else None
            if source is None or n["field"] not in source or not DIGITS.fullmatch(n["written"]):
                out.append({"claim": i, "number": n["written"], "problem": "no valid source"})
                good[plain(n["written"])] += 1  # it is counted here, so the text check below does not count it again
                continue
            truth = source[n["field"]]
            right = plain(n["written"]) in truth if isinstance(truth, set) else agrees(n["written"], truth)
            if not right:
                out.append({"claim": i, "number": n["written"], "field": n["field"], "citation": n["citation"], "problem": "wrong value",
                            "source": None if isinstance(truth, set) else truth})
            good[plain(n["written"])] += 1
        for token in map(plain, DIGITS.findall(claim["text"])):
            if good[token] > 0:
                good[token] -= 1
            else:
                out.append({"claim": i, "number": token, "problem": "no valid source"})
        out += [{"claim": i, "number": w, "problem": "no valid source"} for w in WORDS.findall(claim["text"])]
    return out


def read_nasa(wanted):
    """Read the zip file once. Return the wanted windows and the normal ranges of nominal training approaches."""
    training, seen = [], set()
    with open(RAW / "DASHlink_full_fourclass_raw_meta.csv", newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            record = row["flight_record"]
            month = record[3:9]
            if "200101" <= month <= "200303" and record[:3] != "657":
                datetime.datetime.strptime(record[3:], "%Y%m%d%H%M")
                training.append((record[3:], i, row["label"] == "0"))
    order, nominal = {i: d for d, i, _ in training}, {i for _, i, flag in training if flag}
    use = [j for j, c in enumerate(COLUMNS) if c not in NO_RANGE]
    kept, windows, prints = numpy.empty((len(nominal), 160, len(use)), "float32"), {}, {}
    with zipfile.ZipFile(RAW / "DASHlink_full_fourclass_raw_comp.npz") as z, z.open("data.npy") as f:
        numpy.lib.format.read_magic(f)
        shape, fortran, kind = numpy.lib.format.read_array_header_1_0(f)
        assert shape[1:] == (160, 20) and not fortran
        rows = []
        for i in range(shape[0]):
            raw = f.read(3200 * kind.itemsize)
            if i in order:
                prints.setdefault(hashlib.md5(raw).hexdigest(), []).append(i)
            if i in nominal or i in wanted:
                x = numpy.frombuffer(raw, kind).reshape(160, 20)
                if i in wanted:
                    windows[i] = x
                if i in nominal:
                    kept[len(rows)] = x[:, use]
                    rows.append(i)
    late = {i for same in prints.values() for i in sorted(same, key=lambda i: (order[i], i))[1:]}
    kept = kept[[i not in late for i in rows]]
    ranges = {}
    for k, j in enumerate(use):
        v = kept[:, :, k]
        low, high = numpy.percentile(v, [5, 95], axis=0)
        ranges[COLUMNS[j]] = (low, high, numpy.percentile(((v < low) | (v > high)).sum(1), [50, 95]))
    return windows, ranges, len(kept)


def read_reports():
    with open(RAW / "asrs_unstabilized_approach_1.csv", newline="", encoding="utf-8-sig") as f:
        lines = csv.reader(f)
        next(lines), next(lines)
        return {row[0]: {plain(t) for cell in row[1:] for t in DIGITS.findall(cell)} for row in lines if row}


def fact_finder(approach_id, windows, ranges, reports):
    def facts(citation):
        kind, *rest = citation.split(":")
        if kind == "asrs" and len(rest) == 1 and rest[0] in reports:
            return {"report_text": reports[rest[0]]}
        if kind != "sensor" or len(rest) != 3 or rest[0] != str(approach_id) or rest[1] not in COLUMNS:
            return None
        x, limits = windows[approach_id][:, COLUMNS.index(rest[1])].astype(float), ranges.get(rest[1])
        if rest[2] == "0-159":
            if limits is None:
                return None
            x32 = x.astype("float32")
            shown, low, high = numpy.round(x, 3), numpy.round(limits[0], 3), numpy.round(limits[1], 3)
            return {"seconds_outside_normal": (int(((x32 < limits[0]) | (x32 > limits[1])).sum()),
                                               int(((shown < low) | (shown > high)).sum())),
                    "typical_median": float(limits[2][0]), "typical_95th_percentile": float(limits[2][1])}
        if not rest[2].isdigit() or int(rest[2]) > 159:
            return None
        s = int(rest[2])
        out = {"value": float(x[s]), "second": s}
        if limits is not None:
            low, high = float(limits[0][s]), float(limits[1][s])
            out |= {"normal_low": low, "normal_high": high, "gap": tuple(
                max(0.0, lo - v, v - hi) for lo, v, hi in ((low, float(x[s]), high), (round(low, 3), round(float(x[s]), 3), round(high, 3))))}
        return out
    return facts


def main():
    drafts = []
    for system in ("agent", "baseline", "second"):
        for path in sorted((RUNS / system).glob("*.json")):
            r = json.loads(path.read_text())
            for k, a in enumerate(r["attempts"], 1):
                delivered = k == len(r["attempts"]) and r["status"] == "waiting for analyst"
                if a["draft"].get("claims"):
                    drafts.append((system, r["approach_id"], k, delivered, a["draft"]))
    windows, ranges, count = read_nasa({d[1] for d in drafts})
    reports = read_reports()
    out = [{"system": s, "approach_id": i, "attempt": k, "delivered": delivered,
            "numbers": sum(len(DIGITS.findall(c["text"])) for c in d["claims"]),
            "errors": wrong_numbers(d, fact_finder(i, windows, ranges, reports))} for s, i, k, delivered, d in drafts]
    (RUNS / "errors.json").write_text(json.dumps({"nominal_training_rows": count, "drafts": out}, indent=2))
    for s in ("agent", "baseline", "second"):
        mine = [o for o in out if o["system"] == s and o["delivered"]]
        print(s, len(mine), "delivered drafts,", sum(bool(o["errors"]) for o in mine), "with an error")


if __name__ == "__main__":
    main()
