"""Write the six synthetic approaches for the public demo. They hold no NASA data and no output of a language model.

Python makes the traces and the normal bands, and it copies every number in a draft from them. Case 5 gets one wrong number on
purpose. Run: python scripts/demo_cases.py
"""
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "demo" / "src" / "cases.json"
S = np.arange(160)
DIGITS = {"airspeed": 1, "path": 2, "flaps": 0}
NAMES = {"airspeed": ["Airspeed", "knots"], "path": ["Position against the glide path", "dots, above zero is too high"],
         "flaps": ["Flap position", "percent of the landing setting"]}

SHORT = {"airspeed": "knots", "path": "dots", "flaps": "percent"}


def curve(*points):
    return np.interp(S, *zip(*points))


BANDS = {"airspeed": (curve((0, 152), (70, 122), (159, 120)), curve((0, 186), (70, 140), (159, 136))),
         "path": (curve((0, -0.7), (159, -0.5)), curve((0, 0.7), (159, 0.5))),
         "flaps": (curve((0, 30), (30, 32), (40, 60), (50, 62), (60, 97), (159, 97)), curve((0, 62), (20, 100), (159, 100)))}
NORMAL = {"airspeed": curve((0, 170), (70, 131), (159, 128)), "path": curve((0, 0.1), (60, -0.1), (159, 0)),
          "flaps": curve((0, 45), (28, 45), (36, 72), (46, 72), (56, 100), (159, 100))}


def traces(seed, **change):
    """Add slow movement to each curve, so that the traces do not look ruled. Flaps move in steps and get none."""
    rng, out = np.random.default_rng(seed), {}
    for v, size in (("airspeed", 1.6), ("path", 0.06), ("flaps", 0)):
        wave = np.convolve(rng.normal(size=190), np.ones(31) / 31 ** 0.5, "valid")
        out[v] = np.round({**NORMAL, **change}[v] + size * wave, DIGITS[v])
    return out


def band(v, side):
    return np.round(BANDS[v][side], DIGITS[v])


def fact(x, v, field, second=None):
    """One number of a draft: the text that the draft shows and the place in the trace that it cites."""
    low, high = band(v, 0), band(v, 1)
    value = {"value": lambda: x[v][second], "low": lambda: low[second], "high": lambda: high[second], "second": lambda: second,
             "count": lambda: int(((x[v] < low) | (x[v] > high)).sum())}[field]()
    digits = DIGITS[v] if field in ("value", "low", "high") else 0
    return {"written": f"{value:.{digits}f}", "variable": v, "field": field, "second": second}


def worst(x, v):
    return int(np.maximum(band(v, 0) - x[v], x[v] - band(v, 1)).argmax())


def outside(x, v, name, side):
    s = worst(x, v)
    return [f"{name} was ", fact(x, v, "value", s), f" {SHORT[v]} at second ", fact(x, v, "second", s),
            f", {side} the normal {'high' if side == 'above' else 'low'} of ", fact(x, v, {"above": "high", "below": "low"}[side], s),
            ". It was outside the normal band for ", fact(x, v, "count"), " of the 160 seconds."]


def inside(x, v, name):
    return [f"{name} was outside the normal band for ", fact(x, v, "count"), " seconds."]


def cases():
    fast = curve((0, 180), (60, 163), (110, 148), (159, 131))
    high = curve((0, 0.3), (40, 1.4), (90, 1.2), (130, 0.3), (159, 0.1))
    late = curve((0, 45), (70, 45), (78, 72), (92, 72), (102, 100), (159, 100))
    a, b, c, d, e, f = (traces(1, flaps=late, airspeed=curve((0, 171), (60, 152), (90, 137), (159, 128))), traces(2, path=high), traces(3, airspeed=fast),
                        traces(4), traces(5, airspeed=curve((0, 176), (60, 156), (100, 139), (159, 129))), traces(6))
    f["path"][:] = f["path"][0]
    steps = ["Flaps were at ", fact(a, "flaps", "value", 65), " percent at second ", fact(a, "flaps", "second", 65), " and reached ",
             fact(a, "flaps", "value", 102), " percent at second ", fact(a, "flaps", "second", 102), "."]
    right = [outside(e, "airspeed", "Airspeed", "above"), inside(e, "flaps", "Flap position")]
    wrong = json.loads(json.dumps(right))
    wrong[0][1]["written"] = f"{float(wrong[0][1]['written']) + 10:.1f}"
    out = [("Flaps late", "The flaps reached their landing setting later than normal.", a,
            [[outside(a, "flaps", "Flap position", "below"), steps, outside(a, "airspeed", "Airspeed", "above")]]),
           ("Path high", "The aircraft was above the normal path down to the runway.", b,
            [[outside(b, "path", "The position against the glide path", "above"), inside(b, "airspeed", "Airspeed"), inside(b, "flaps", "Flap position")]]),
           ("Speed high", "The aircraft was faster than normal.", c,
            [[outside(c, "airspeed", "Airspeed", "above"), inside(c, "path", "The position against the glide path")]]),
           ("Speed high", "The aircraft was faster than normal.", e, [wrong, right]),
           ("Frozen sensor", "One sensor shows the same value for the whole window.", f, []),
           ("Normal", "The readings follow the normal band.", d,
            [[inside(d, "airspeed", "Airspeed"), inside(d, "path", "The position against the glide path"), inside(d, "flaps", "Flap position")]])]
    return {"names": NAMES, "bands": {v: [band(v, 0).tolist(), band(v, 1).tolist()] for v in BANDS},
            "cases": [{"id": f"DEMO {i}", "class": k, "meaning": m, "traces": {v: y.tolist() for v, y in x.items()}, "attempts": t}
                      for i, (k, m, x, t) in enumerate(out, 1)]}


if __name__ == "__main__":
    OUT.write_text(json.dumps(cases(), separators=(",", ":")) + "\n")
