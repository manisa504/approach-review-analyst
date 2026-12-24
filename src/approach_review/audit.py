"""Gate 0 data audit. Run: uv run python -m approach_review.audit

Reads the NASA files in data/raw and writes reports/gate0.json. Every number comes from the files.
"""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.tree import DecisionTreeClassifier, export_text

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
NPZ = RAW / "DASHlink_full_fourclass_raw_comp.npz"
META = RAW / "DASHlink_full_fourclass_raw_meta.csv"
PDF = RAW / "DASHlink_full_data_documentation.pdf"
WINDOWS = ROOT / "data" / "prepared" / "data.npy"
LABELS = ROOT / "data" / "prepared" / "label.npy"
REPORT = ROOT / "reports" / "gate0.json"

CLASSES = {0: "nominal", 1: "speed_high", 2: "path_high", 3: "flaps_late"}
VARIABLES = [
    "aileron_left", "aileron_right", "angle_of_attack", "altitude", "airspeed", "selected_course", "drift_angle",
    "elevator_left", "flap_position", "glideslope", "selected_heading", "localizer", "core_speed", "total_pressure",
    "pitch", "roll", "rudder", "true_heading", "vertical_acceleration", "wind_speed"]
# The variable that NASA's authors name as the main one behind each class (Memarzadeh et al., NTRS 20205009941).
RULE_VARIABLE = {1: "airspeed", 2: "glideslope", 3: "flap"}
# Wide bounds chosen for this audit. NASA does not publish valid ranges.
BOUNDS = {"altitude": (-1500, 20000), "airspeed": (40, 400), "pitch": (-45, 45), "roll": (-90, 90),
          "true_heading": (-180, 180), "vertical_acceleration": (-3, 5), "wind_speed": (0, 200)}
JUMPS = {"altitude": 500, "airspeed": 20}  # largest believable change in one second, chosen for this audit
PARTS = [("training", "2001-01-01", "2003-04-01"), ("validation", "2003-04-01", "2003-10-01"),
         ("test", "2003-10-01", "2004-10-01")]  # 2009 and 2010 are excluded: some are copies of 2001 to 2003 windows
FAULTY_AIRCRAFT = "657"  # every approach before 2003 is labeled speed high, at normal speeds
BLOCK = 2000


def load_meta():
    meta = pd.read_csv(META, dtype={"flight_record": str, "departure_runway": str, "arrival_runway": str})
    meta["aircraft"] = meta.flight_record.str[:3]
    meta["date"] = pd.to_datetime(meta.flight_record.str[3:], format="%Y%m%d%H%M", errors="coerce")
    meta["part"] = "excluded"
    for name, start, end in PARTS:
        meta.loc[(meta.date >= start) & (meta.date < end), "part"] = name
    return meta


def prepare():
    """Unpack the arrays once so that they can be read from disk in blocks."""
    WINDOWS.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(NPZ) as archive:
        for member, target in (("data.npy", WINDOWS), ("label.npy", LABELS)):
            if not target.exists():
                partial = target.with_suffix(".partial")
                with archive.open(member) as source, open(partial, "wb") as sink:
                    shutil.copyfileobj(source, sink, 1 << 22)
                partial.rename(target)


def quality(x):
    """Return counts for each window and variable."""
    out = {"nonfinite": (~np.isfinite(x)).sum(axis=1), "flat": np.ptp(x, axis=1) == 0,
           "outside": np.zeros((len(x), x.shape[2]), int), "jump": np.zeros((len(x), x.shape[2]), int)}
    for name, (low, high) in BOUNDS.items():
        j = VARIABLES.index(name)
        out["outside"][:, j] = ((x[:, :, j] < low) | (x[:, :, j] > high)).sum(axis=1)
    for name, limit in JUMPS.items():
        j = VARIABLES.index(name)
        out["jump"][:, j] = (np.abs(np.diff(x[:, :, j], axis=1)) > limit).sum(axis=1)
    return out


def features(x):
    """Simple summaries that a fixed limit could use. The window ends shortly after 500 ft."""
    out = {}
    for name, j in (("airspeed", 4), ("glideslope", 9), ("flap", 8)):
        v = x[:, :, j]
        for part, w in (("all", v), ("last80", v[:, -80:]), ("last40", v[:, -40:])):
            s = np.sort(w, axis=1)
            out[f"{name}_max_{part}"], out[f"{name}_min_{part}"] = s[:, -1], s[:, 0]
            out[f"{name}_mean_{part}"] = w.mean(axis=1)
            for k in (5, 15):  # the value that the signal stays above, or below, for k seconds in total
                out[f"{name}_held_above_{k}s_{part}"], out[f"{name}_held_below_{k}s_{part}"] = s[:, -k], s[:, k - 1]
        for second in range(0, 160, 20):
            out[f"{name}_at_{second}s"] = v[:, second]
        out[f"{name}_at_159s"] = v[:, 159]
    flap = x[:, :, 8]
    moving = flap < flap[:, -1:] - 50  # 50 raw counts is far above the sensor noise and far below one flap step
    out["flap_seconds_before_final_setting"] = np.where(moving.any(1), 160 - np.argmax(moving[:, ::-1], axis=1), 0)
    above_end = x[:, :, 3] - x[:, -1:, 3]
    out["flap_height_above_window_end_at_final_setting"] = np.take_along_axis(
        above_end, np.minimum(out["flap_seconds_before_final_setting"], 159)[:, None], axis=1)[:, 0]
    out["airspeed_max_above_last_second"] = x[:, :, 4].max(1) - x[:, -1, 4]
    return out


HEIGHTS = range(0, 1300, 100)


def at_heights(x):
    """Airspeed and glide slope at set heights above the altitude in the last second of the window."""
    above_end = x[:, :, 3] - x[:, -1:, 3]
    second = np.column_stack([np.abs(above_end - h).argmin(axis=1) for h in HEIGHTS])
    return {1: np.take_along_axis(x[:, :, 4], second, 1), 2: np.take_along_axis(x[:, :, 9], second, 1)}


def copies(meta, digests):
    """Describe windows whose 3,200 values are identical."""
    d = meta.assign(digest=digests).sort_values("date", kind="stable")
    pairs = d[d.digest.duplicated(keep=False)].groupby("digest")
    if (pairs.size() != 2).any():
        raise SystemExit("A window has more than one copy. Review the duplicate report.")
    first, last = pairs.first(), pairs.last()
    late = last.date.dt.year >= 2009
    used = (first.part != "excluded") & (last.part != "excluded")
    return {"pairs": len(first), "pairs_with_different_labels": int((first.label != last.label).sum()),
            "pairs_with_a_2009_or_2010_date_and_an_earlier_copy": int((late & (first.date.dt.year < 2009)).sum()),
            "years_between_those_copies": {str(k): int(v) for k, v in
                                           (last.date.dt.year - first.date.dt.year)[late].value_counts().items()},
            "pairs_across_training_validation_and_test": int((used & (first.part != last.part)).sum()),
            "pairs_inside_one_part": {str(k): int(v) for k, v in first.part[used & (first.part == last.part)]
                                      .value_counts().items()}}


def f1(y, p):
    hit = np.sum(y & p)
    return 2 * hit / max(np.sum(y) + np.sum(p), 1)


def best_limit(x, y, above):
    """Find the limit with the best F1 for the rule x >= limit, or x <= limit."""
    order = np.argsort(-x if above else x, kind="stable")
    v, hits = x[order], np.cumsum(y[order])
    last = np.r_[v[1:] != v[:-1], True]  # tied values must fall on the same side
    score = np.where(last, 2 * hits / (np.arange(1, len(x) + 1) + y.sum()), -1)
    i = int(np.argmax(score))
    return float(v[i]), float(score[i])


def answer(score):
    return "yes" if score >= 0.95 else "partly" if score >= 0.80 else "no"


def scores(y, p):
    hit = int(np.sum(y & p))
    return {"precision": hit / max(int(p.sum()), 1), "recall": hit / int(y.sum()), "f1": float(f1(y, p))}


def label_question(table, labels, months):
    """Score simple limits on held out months of the training period."""
    names = list(table)
    x = np.column_stack([table[n] for n in names])
    folds = list(GroupKFold(5).split(x, groups=months))
    result = {}
    for c in (1, 2, 3):
        y = labels == c
        own = [i for i, n in enumerate(names) if n.startswith(RULE_VARIABLE[c])]

        def choose(rows):
            tries = [(best_limit(x[rows, i], y[rows], a), i, a) for i in own for a in (True, False)]
            (limit, _), i, a = max(tries, key=lambda t: t[0][1])
            return limit, i, a

        def grow(rows):
            tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=20, random_state=0).fit(x[rows], y[rows])
            cut, _ = best_limit(tree.predict_proba(x[rows])[:, 1], y[rows], True)
            return tree, cut

        single, small = np.zeros(len(y), bool), np.zeros(len(y), bool)
        for fit, held in folds:
            limit, i, a = choose(fit)
            single[held] = x[held, i] >= limit if a else x[held, i] <= limit
            tree, cut = grow(fit)
            small[held] = tree.predict_proba(x[held])[:, 1] >= cut
        limit, i, a = choose(np.arange(len(y)))
        tree, _ = grow(np.arange(len(y)))
        best = max(f1(y, single), f1(y, small))
        result[CLASSES[c]] = {
            "rows": int(y.sum()), "single_limit": scores(y, single), "small_tree": scores(y, small),
            "single_limit_rule": f"{names[i]} {'>=' if a else '<='} {limit:.4g}",
            "small_tree_rules": export_text(tree, feature_names=names, decimals=3).splitlines(),
            "simple_limits_reproduce_label": answer(best)}
    return result


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    prepare()
    meta, data = load_meta(), np.load(WINDOWS, mmap_mode="r")
    labels = np.load(LABELS).ravel().astype(int)
    if data.shape != (len(meta), 160, 20) or not np.array_equal(labels, meta.label):
        raise SystemExit("The main file and the metadata CSV do not match. Stop and check the download.")
    q, f, ranges, digests, heights = [], [], [], [], []
    for start in range(0, len(data), BLOCK):
        x = np.array(data[start:start + BLOCK])
        q.append(quality(x))
        f.append(features(x))
        heights.append(at_heights(x))
        ranges.append((np.nanmin(x, axis=(0, 1)), np.nanmax(x, axis=(0, 1))))
        digests += [hashlib.sha256(w.tobytes()).hexdigest() for w in x]
    q = {k: np.concatenate([b[k] for b in q]) for k in q[0]}
    f = {k: np.concatenate([b[k] for b in f]) for k in f[0]}
    train = (meta.part == "training").to_numpy()
    ask = lambda use: label_question({k: v[use] for k, v in f.items()}, labels[use],
                                     meta.date[use].dt.strftime("%Y%m").astype(int).to_numpy())
    faulty = (meta.aircraft == FAULTY_AIRCRAFT).to_numpy()
    first_answer = ask(train)
    train = train & ~faulty
    question = ask(train)
    heights_1000 = np.concatenate([b[1][:, list(HEIGHTS).index(1000)] for b in heights])
    middle = lambda use: float(np.median(heights_1000[use]))
    early = (meta.date >= "2001-01-01").to_numpy() & (meta.date < "2003-01-01").to_numpy()
    fault = {"aircraft": FAULTY_AIRCRAFT, "rows": int(faulty.sum()), "rows_2001_to_2002": int((faulty & early).sum()),
             "speed_high_labels_2001_to_2002": int((faulty & early & (labels == 1)).sum()),
             "highest_speed_high_share_of_another_aircraft_2001_to_2002": float(
                 (meta.label[early & ~faulty] == 1).groupby(meta.aircraft[early & ~faulty]).mean().max()),
             "median_knots_at_1000ft": {"its_speed_high_rows_2001_to_2002": middle(faulty & early & (labels == 1)),
                                        "speed_high_training_rows_of_other_aircraft": middle(train & (labels == 1)),
                                        "nominal_training_rows_of_other_aircraft": middle(train & (labels == 0))}}
    by_height = {}
    for c in (1, 2):
        v = np.concatenate([b[c] for b in heights])[train]
        tries = [(best_limit(v[:, k], labels[train] == c, True), h) for k, h in enumerate(HEIGHTS)]
        by_height[CLASSES[c]] = [{"feet_above_window_end": h, "limit": limit, "f1": score} for (limit, score), h in tries]
    low, high = np.min([r[0] for r in ranges], axis=0), np.max([r[1] for r in ranges], axis=0)
    count = lambda column: {str(k): int(v) for k, v in column.value_counts().items()}
    by_class = lambda column: {str(k): {CLASSES[c]: int(n) for c, n in row.items()}
                               for k, row in pd.crosstab(column, meta.label).iterrows()}
    report = {
        "gate": 0,
        "files": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in (NPZ, META, PDF)},
        "shape": list(data.shape), "dtype": str(data.dtype), "labels_match_csv": True,
        "class_counts": {CLASSES[k]: int(v) for k, v in meta.label.value_counts().items()},
        "metadata": {
            "fields": ["data_instance", "flight_record", "departure_airport", "departure_runway", "arrival_airport",
                       "arrival_runway", "label"],
            "blank_fields": int(meta.isna().sum().sum()), "repeated_flight_records": int(meta.flight_record.duplicated().sum()),
            "aircraft": int(meta.aircraft.nunique()), "arrival_airports": int(meta.arrival_airport.nunique()),
            "top_arrival_airports": dict(list(count(meta.arrival_airport).items())[:5]),
            "classes_by_year": by_class(meta.date.dt.year)},
        "duplicates": copies(meta, digests),
        "quality": {
            "nonfinite_values": int(q["nonfinite"].sum()),
            "windows_with_nonfinite_values": int((q["nonfinite"].sum(1) > 0).sum()),
            "windows_with_jump": {n: int((q["jump"][:, VARIABLES.index(n)] > 0).sum()) for n in JUMPS},
            "bounds_and_jump_limits": {"bounds": BOUNDS, "jumps_per_second": JUMPS,
                                       "note": "Chosen for this audit. NASA does not publish valid ranges."},
            "by_variable": {n: {"min": float(low[j]), "max": float(high[j]), "flat_windows": int(q["flat"][:, j].sum()),
                                **({"windows_outside_bounds": int((q["outside"][:, j] > 0).sum())} if n in BOUNDS else {})}
                            for j, n in enumerate(VARIABLES)}},
        "faulty_labels": fault,
        "label_question": {
            "question": "Do simple limits on the recorded variables reproduce the labels?",
            "method": "Training period without the faulty aircraft. Five folds grouped by month. Each score is on held out months.",
            "scale": "F1 of 0.95 or more is yes, 0.80 to 0.95 is partly, below 0.80 is no. Fixed before the run.",
            "classes": question,
            "first_answer_with_faulty_aircraft": {k: {m: v[m] for m in ("rows", "single_limit", "small_tree", "simple_limits_reproduce_label")}
                                                  for k, v in first_answer.items()},
            "after_the_result": {"note": "Extra look at training rows, made after the scores above were known. Not held out.",
                                 "limits_by_height": by_height}},
        "split": {"rule": "By date in the flight record", "periods": {n: [s, e] for n, s, e in PARTS},
                  "classes": by_class(meta.part)}}
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"class_counts": report["class_counts"], "duplicates": report["duplicates"],
                      "label_question": {k: {m: v[m] for m in ("single_limit", "small_tree", "single_limit_rule",
                       "simple_limits_reproduce_label")} for k, v in question.items()}}, indent=2))


if __name__ == "__main__":
    main()
