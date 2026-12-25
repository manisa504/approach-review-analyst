"""Compare each claim in a draft with its source. An empty list means that the draft passes.

The checker reads the NASA file and the ASRS export itself. It does not trust the text of a tool result.
"""
import copy
import re
from collections import Counter

import numpy as np

from approach_review import evidence

NUMBER = re.compile(r"(?<![\w.])[-\u2212]?\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?")
SPELLED = re.compile(r"\b(zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|"
                     r"sixty|seventy|eighty|ninety|hundreds?|thousands?|dozens?|twice|double|triple|half|quarter)\b", re.I)
SIDE = re.compile(r"\b(above|below|over|under|within|inside)\s+(?:the\s+|its\s+)?normal", re.I)
BLAME = re.compile(r"pilot error|human error|\bblam|\bfault|negligen|careless|reckless|incompeten|should have|unsafe|dangerous", re.I)
CAUSE = re.compile(r"\bpilots?\b|\bcrews?\b|\bcaptain|first officer|\bcaus(?:e|ed|es|ing)\b|because|due to|as a result|"
                   r"\bled to\b|resulted? (?:in|from)", re.I)
POINT = {"value", "second", "normal_low", "normal_high", "gap"}
COUNT = {"seconds_outside_normal": "seconds_outside_normal", "typical_median": "median", "typical_95th_percentile": "95th_percentile"}


def clean(written):
    return written.replace(",", "").replace("\u2212", "-")


def equal(written, source):
    """A written number may be rounded, but only to the digits that it shows."""
    text = clean(written)
    digits = len(text.partition(".")[2])
    return abs(float(text) - source) <= 0.5 * 10 ** -digits + 1e-6


def parse(citation, approach_id):
    """Return (variable, second) for a sensor citation of this approach. The second is None for the whole window."""
    m = re.fullmatch(r"sensor:(\d+):(\w+):(\d+|0-159)", citation)
    if not m or int(m[1]) != approach_id or m[2] not in evidence.VARIABLES:
        return None
    if m[3] == "0-159":
        return (m[2], None) if m[2] in evidence.COMPARED else None
    return (m[2], int(m[3])) if int(m[3]) <= 159 else None


def point(approach_id, variable, second):
    """The recorded value and its normal range, read from the files."""
    value = float(evidence.same_precision(evidence.window(approach_id)[second, evidence.VARIABLES.index(variable)]))
    out = {"value": value, "second": second}
    if variable in evidence.COMPARED:
        n, j = evidence.sources()[2], evidence.COMPARED.index(variable)
        low, high = float(n["low"][second, j]), float(n["high"][second, j])
        out |= {"normal_low": low, "normal_high": high, "gap": max(low - value, value - high, 0.0)}
    return out


def source(citation, field, approach_id):
    """Look up one number. Return None when the citation does not support the field."""
    at = parse(citation, approach_id)
    if at and at[1] is not None and field in POINT:
        return point(approach_id, *at).get(field)
    if at and at[1] is None and field in COUNT:
        c = evidence.compare(approach_id, at[0])
        return {**c, **c["seconds_outside_normal_in_typical_nominal_approach"]}[COUNT[field]]
    return None


def report(citation):
    m = re.fullmatch(r"asrs:(\d+)", citation)
    return evidence.reports().loc[m[1]] if m and m[1] in evidence.reports().index else None


def check_claim(claim, approach_id, found):
    text, cited, bad = claim["text"], claim["citations"], []
    prefix = "asrs:" if claim["kind"] == "report" else "sensor:"
    if not cited:
        bad.append("FR 03: the claim has no citation.")
    for c in cited:
        exists = report(c) is not None if prefix == "asrs:" else parse(c, approach_id) is not None
        if not c.startswith(prefix) or not exists:
            bad.append(f"FR 03: {c} is not a valid source for a {claim['kind']} claim about this approach.")
        elif prefix == "asrs:" and found is not None and c not in found:
            bad.append(f"FR 03: {c} was not returned by the search in this run.")
    listed = Counter(clean(n["written"]) for n in claim["numbers"])
    for w in ((Counter(map(clean, NUMBER.findall(text))) - listed) + (listed - Counter(map(clean, NUMBER.findall(text))))):
        bad.append(f"FR 04: the number {w} is not both in the text and in the numbers list.")
    if m := SPELLED.search(text):
        bad.append(f"FR 04: '{m[0]}' is a number in words. Use digits with a citation, or remove it.")
    for n in claim["numbers"]:
        if n["citation"] not in cited:
            bad.append(f"FR 04: {n['citation']} is not in the claim's citations.")
        if not re.fullmatch(r"-?\d+(\.\d+)?", clean(n["written"])):
            bad.append(f"FR 04: '{n['written']}' is not a plain number.")
        elif prefix == "asrs:":
            r = report(n["citation"])
            words = [] if r is None else map(clean, NUMBER.findall(f"{r.synopsis} {r.narrative} {r.aircraft} {r.name}"))
            if n["field"] != "report_text" or clean(n["written"]) not in set(words):
                bad.append(f"FR 04: {n['written']} is not in {n['citation']}.")
        else:
            true = source(n["citation"], n["field"], approach_id)
            if true is None:
                bad.append(f"FR 04: {n['citation']} has no field {n['field']}.")
            elif not equal(n["written"], true):
                bad.append(f"FR 04: {n['written']} does not match {n['field']} of {n['citation']}, which is {true:.3f}.")
    if prefix == "sensor:":
        at = [parse(c, approach_id) for c in cited]
        at = [a for a in at if a and a[1] is not None]
        sides = {m.lower() for m in SIDE.findall(text)}
        if len(at) == 1 and len(sides) == 1 and "normal_low" in (p := point(approach_id, *at[0])):
            true = "above" if p["value"] > p["normal_high"] else "below" if p["value"] < p["normal_low"] else "within"
            said = {"over": "above", "under": "below", "inside": "within"}.get(s := sides.pop(), s)
            if said != true:
                bad.append(f"FR 04: the text says {said} normal, but the value is {true} the normal range.")
        if m := CAUSE.search(text):
            bad.append(f"FR 06: '{m[0]}' names a person or a cause. Sensor data cannot show that.")
    if m := BLAME.search(text):
        bad.append(f"FR 06: '{m[0]}' is a blocked phrase.")
    return bad


def check(draft, approach_id, found=None):
    """List every problem in a draft. found holds the ASRS citations that the search returned to the agent."""
    if not any(c["kind"] == "sensor" for c in draft["claims"]):
        return ["FR 03: the draft has no sensor claim."]
    return [f"Claim {i}: {p}" for i, c in enumerate(draft["claims"], 1) for p in check_claim(c, approach_id, found)]


def plant(draft, count, seed):
    """Copy a draft and make one number wrong in each copy. This is only for testing the checker."""
    rng, out = np.random.default_rng(seed), []
    places = [(i, j) for i, c in enumerate(draft["claims"]) for j in range(len(c["numbers"])) if c["kind"] == "sensor"]
    kinds = ["last digit", "last digit in the text only", "sign", "ten times", "value of another field"]
    while len(out) < count:
        kind = kinds[(seed + len(out)) % len(kinds)]
        i, j = places[rng.integers(len(places))]
        changed = copy.deepcopy(draft)
        claim = changed["claims"][i]
        n = claim["numbers"][j]
        old, step = n["written"], 10.0 ** -len(clean(n["written"]).partition(".")[2])
        digits, value = len(clean(old).partition(".")[2]), float(clean(old))
        if kind == "value of another field":
            others = [m["written"] for m in claim["numbers"] if clean(m["written"]) != clean(old)]
            if not others:
                kind, new = "last digit", f"{value + step:.{digits}f}"
            else:
                new = others[rng.integers(len(others))]
        else:
            new = f"{ {'sign': -value, 'ten times': value * 10}.get(kind, value + step * (1 if rng.random() < 0.5 else -1)):.{digits}f}"
        spots = [m for m in NUMBER.finditer(claim["text"]) if m[0] == old]
        if not spots or float(clean(new)) == value:
            continue
        claim["text"] = claim["text"][:spots[0].start()] + new + claim["text"][spots[0].end():]
        if kind != "last digit in the text only":
            n["written"] = new
        out.append({"kind": kind, "old": old, "new": new, "draft": changed})
    return out
