"""Gate 1 detectors. Run "python -m approach_review.detector train", commit, then "... test" once.

specs/evaluation.md holds the rules that this file follows.
"""
import hashlib
import itertools
import json
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from approach_review import audit
from approach_review.audit import BLOCK, CLASSES, ROOT, VARIABLES

PREPARED = ROOT / "data" / "prepared"
TABLE = PREPARED / "features.joblib"
MODELS = PREPARED / "detectors.joblib"
FROZEN = ROOT / "reports" / "gate1_frozen.json"
RESULT = ROOT / "reports" / "gate1.json"
SKIP = {"selected_course", "selected_heading", "true_heading"}
PROFILE = ["airspeed", "glideslope", "flap_position", "localizer", "core_speed", "pitch", "angle_of_attack"]
SEED = 0


def summary(x):
    """Summary features for windows shaped (n, 160, 20)."""
    out = dict(audit.features(x))
    for j, name in enumerate(VARIABLES):
        if name not in SKIP and name != "altitude":
            v = x[:, :, j]
            out[f"{name}_mean"], out[f"{name}_std"] = v.mean(axis=1), v.std(axis=1)
            out[f"{name}_min"], out[f"{name}_max"] = v.min(axis=1), v.max(axis=1)
    altitude = x[:, :, 3]
    above_end = altitude - altitude[:, -1:]
    out["height_lost"] = above_end[:, 0]
    descent = np.zeros_like(altitude)  # feet lost over the previous 10 seconds
    descent[:, 10:] = altitude[:, :-10] - altitude[:, 10:]
    n = np.arange(len(x))
    for h in range(0, 1500, 100):
        second = np.abs(above_end - h).argmin(axis=1)
        for name in PROFILE:
            out[f"{name}_at_{h}ft"] = x[n, second, VARIABLES.index(name)]
        out[f"descent_at_{h}ft"] = descent[n, second]
    return out


def table():
    """Build the feature table once, with a fingerprint of every window."""
    if not TABLE.exists():
        data, parts, prints = np.load(audit.WINDOWS, mmap_mode="r"), [], []
        for start in range(0, len(data), BLOCK):
            x = np.array(data[start:start + BLOCK])
            parts.append(pd.DataFrame(summary(x)).astype("float32"))
            prints += [hashlib.sha256(w.tobytes()).hexdigest() for w in x]
        joblib.dump((pd.concat(parts, ignore_index=True), prints), TABLE)
    return joblib.load(TABLE)


def rows():
    """Row numbers for each part, without the later copy of an identical window or the aircraft with faulty labels."""
    meta, (_, prints) = audit.load_meta(), table()
    meta["print"] = prints
    used = meta[(meta.part != "excluded") & (meta.aircraft != audit.FAULTY_AIRCRAFT)].sort_values("date", kind="stable").drop_duplicates("print")
    return {p: np.sort(used.index[used.part == p].to_numpy()) for p in ("training", "validation", "test")}


def confusion(truth, guess):
    return np.bincount(truth * 4 + guess, minlength=16).reshape(4, 4)


def score(m):
    """Scores from a confusion matrix with truth in rows."""
    out, f1s = {}, []
    for c, name in CLASSES.items():
        hit, flagged, real = m[c, c], m[:, c].sum(), m[c].sum()
        f = 2 * hit / max(flagged + real, 1)
        out[name] = {"precision": float(hit / max(flagged, 1)), "recall": float(hit / max(real, 1)), "f1": float(f)}
        f1s.append(f)
    out["macro_f1"] = float(np.mean(f1s))
    out["false_alarms_per_1000"] = float(1000 * m[0, 1:].sum() / m.sum())
    return out


def fire(flags, order):
    """Turn one flag for each class into one class. The first class in order wins."""
    guess = np.zeros(len(flags[1]), int)
    for c in reversed(order):
        guess[flags[c]] = c
    return guess


def precision_order(flags, y):
    return sorted((1, 2, 3), key=lambda c: -np.sum(flags[c] & (y == c)) / max(flags[c].sum(), 1))


class Limits:
    """One limit for each unusual class."""

    def fit(self, x, y, xv, yv):
        self.rules = {}
        for c in (1, 2, 3):
            tries = []
            for name, above in itertools.product(x.columns, (True, False)):
                limit, _ = audit.best_limit(x[name].to_numpy(), y == c, above)
                v = xv[name].to_numpy()
                tries.append((audit.f1(yv == c, v >= limit if above else v <= limit), name, above, limit))
            _, name, above, limit = max(tries)
            self.rules[c] = (name, above, limit)
        self.order = precision_order(self.flags(xv), yv)
        return self

    def flags(self, x):
        return {c: (x[n].to_numpy() >= v) if a else (x[n].to_numpy() <= v) for c, (n, a, v) in self.rules.items()}

    def decide(self, x):
        return fire(self.flags(x), self.order)

    def describe(self):
        return {CLASSES[c]: f"{n} {'>=' if a else '<='} {v:.4g}" for c, (n, a, v) in self.rules.items()}


class SmallTrees:
    """One tree with three levels for each unusual class."""

    def fit(self, x, y, xv, yv):
        self.trees = {}
        for c in (1, 2, 3):
            t = DecisionTreeClassifier(max_depth=3, min_samples_leaf=20, random_state=SEED).fit(x, y == c)
            self.trees[c] = (t, audit.best_limit(t.predict_proba(x)[:, 1], y == c, True)[0])
        self.order = precision_order(self.flags(xv), yv)
        return self

    def flags(self, x):
        return {c: t.predict_proba(x)[:, 1] >= cut for c, (t, cut) in self.trees.items()}

    def decide(self, x):
        return fire(self.flags(x), self.order)

    def describe(self):
        return {CLASSES[c]: "three level tree" for c in self.trees}


class Calibrated:
    """A model, a calibration step and one decision weight for each class."""

    def __init__(self, model, settings):
        self.model, self.settings = model, settings

    def calibrate(self, xv, yv):
        self.scale = LogisticRegression(C=1.0, max_iter=2000).fit(self.logs(xv), yv)
        p, best = self.proba(xv), (-1, None)
        steps = [0.5, 0.7, 1, 1.4, 2, 2.8, 4, 5.6, 8]
        for w in itertools.product(steps, repeat=3):
            weight = np.array([1, *w])
            best = max(best, (score(confusion(yv, (p * weight).argmax(1)))["macro_f1"], tuple(weight.tolist())))
        self.weight = np.array(best[1])
        return self

    def raw(self, x):
        return self.model.predict_proba(x)

    def logs(self, x):
        return np.log(np.clip(self.raw(x), 1e-6, 1))

    def proba(self, x):
        return self.scale.predict_proba(self.logs(x))

    def decide(self, x):
        return (self.proba(x) * self.weight).argmax(1)

    def describe(self):
        return {**self.settings, "decision_weights": dict(zip(CLASSES.values(), self.weight.tolist()))}


def fit_logistic(x, y, xv, yv):
    tries = []
    for c in (0.01, 0.1, 1.0):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=1000)).fit(x, y)
        tries.append((log_loss(yv, m.predict_proba(xv)), c, m))
        print("logistic", c, round(tries[-1][0], 5), "iterations", m[-1].n_iter_, flush=True)
    loss, c, m = min(tries, key=lambda t: t[0])
    return Calibrated(m, {"C": c, "validation_log_loss": loss})


def fit_lightgbm(x, y, xv, yv):
    import lightgbm as lgb  # needs the OpenMP library, see README.md
    tries = []
    for leaves, child in itertools.product((15, 63), (20, 100)):
        m = lgb.LGBMClassifier(n_estimators=2000, learning_rate=0.05, num_leaves=leaves, min_child_samples=child,
                               subsample=0.8, subsample_freq=1, colsample_bytree=0.5, random_state=SEED,
                               deterministic=True, force_row_wise=True, n_jobs=4, verbose=-1)
        m.fit(x, y, eval_set=[(xv, yv)], callbacks=[lgb.early_stopping(50, verbose=False)])
        tries.append((log_loss(yv, m.predict_proba(xv)), leaves, child, m))
        print("lightgbm", leaves, child, m.best_iteration_, round(tries[-1][0], 5), flush=True)
    loss, leaves, child, m = min(tries, key=lambda t: t[0])
    return Calibrated(m, {"num_leaves": leaves, "min_child_samples": child, "trees": int(m.best_iteration_),
                          "validation_log_loss": loss})


def train():
    if RESULT.exists():
        raise SystemExit("The test split is already scored. Training again would break the rules.")
    features, _ = table()
    y, r = audit.load_meta().label.to_numpy(), rows()
    x, yt, xv, yv = features.loc[r["training"]], y[r["training"]], features.loc[r["validation"]], y[r["validation"]]
    models = {"fixed_limits": Limits().fit(x, yt, xv, yv), "small_trees": SmallTrees().fit(x, yt, xv, yv)}
    for name, fit in (("logistic_regression", fit_logistic), ("lightgbm", fit_lightgbm)):
        models[name] = fit(x, yt, xv, yv).calibrate(xv, yv)
    versions = {n: joblib.hash(m)[:12] for n, m in models.items()}
    joblib.dump({"models": models, "versions": versions, "columns": list(features.columns)}, MODELS)
    out = {n: {"version": versions[n], "settings": m.describe(),
               "validation_scores_optimistic": score(confusion(yv, m.decide(xv)))} for n, m in models.items()}
    chosen = max(("fixed_limits", "logistic_regression", "lightgbm"),
                 key=lambda n: out[n]["validation_scores_optimistic"]["macro_f1"])
    FROZEN.write_text(json.dumps({"rows": {k: len(v) for k, v in r.items()}, "features": len(features.columns),
                                  "chosen_detector": chosen, "model_file_sha256": audit.sha256(MODELS),
                                  "models": out}, indent=2) + "\n")
    print(json.dumps({n: [v["settings"], v["validation_scores_optimistic"]] for n, v in out.items()}, indent=1), chosen)


def calibration_error(p, y, groups=15):
    """Mean gap between stated confidence and accuracy, for the most likely class."""
    top, right = p.max(1), p.argmax(1) == y
    order = np.array_split(np.argsort(top, kind="stable"), groups)
    return float(sum(len(g) * abs(top[g].mean() - right[g].mean()) for g in order) / len(y))


def interval(values):
    return [float(v) for v in np.percentile(values, [2.5, 97.5])]


def test():
    if RESULT.exists():
        raise SystemExit("The test split is already scored. The result is frozen.")
    frozen = json.loads(FROZEN.read_text())
    if audit.sha256(MODELS) != frozen["model_file_sha256"]:
        raise SystemExit("The model file differs from reports/gate1_frozen.json.")
    bundle = joblib.load(MODELS)
    models = bundle["models"]
    features, _ = table()
    meta, r = audit.load_meta(), rows()["test"]
    x, y = features.loc[r], meta.label.to_numpy()[r]
    day = pd.factorize(meta.date.iloc[r].dt.date)[0]
    out, resampled = {}, {}
    picks = np.random.default_rng(SEED).integers(0, day.max() + 1, (2000, day.max() + 1))
    for name, m in models.items():
        guess = m.decide(x)
        by_day = np.zeros((day.max() + 1, 16), int)
        np.add.at(by_day, (day, y * 4 + guess), 1)
        boot = [score(by_day[p].sum(0).reshape(4, 4)) for p in picks]
        resampled[name] = np.array([b["macro_f1"] for b in boot])
        total = confusion(y, guess)
        s = score(total)
        s["intervals_95"] = {"macro_f1": interval(resampled[name]),
                             "false_alarms_per_1000": interval([b["false_alarms_per_1000"] for b in boot]),
                             **{c: {k: interval([b[c][k] for b in boot]) for k in ("precision", "recall", "f1")}
                                for c in CLASSES.values()}}
        s["confusion_truth_in_rows"] = total.tolist()
        if isinstance(m, Calibrated):
            s["calibration_error"] = {"before": calibration_error(m.raw(x), y), "after": calibration_error(m.proba(x), y)}
        out[name] = {"version": bundle["versions"][name], **s}
    names = list(models)
    differences = {f"{a} minus {b}": {"macro_f1": out[a]["macro_f1"] - out[b]["macro_f1"],
                                      "interval_95": interval(resampled[a] - resampled[b])}
                   for i, b in enumerate(names) for a in names[i + 1:]}
    chosen = frozen["chosen_detector"]
    RESULT.write_text(json.dumps({"gate": 1, "test_rows": len(r), "test_days": int(day.max() + 1),
                                  "test_classes": {CLASSES[c]: int((y == c).sum()) for c in CLASSES},
                                  "chosen_detector": chosen, "detectors": out, "macro_f1_differences": differences},
                                 indent=2) + "\n")
    joblib.dump({"rows": r, "guess": {n: m.decide(x) for n, m in models.items()}}, PREPARED / "gate1_test_guesses.joblib")
    print(RESULT.read_text())


class Detector:
    """Score one 160 by 20 window."""

    def __init__(self, name=None):
        bundle = joblib.load(MODELS)
        name = name or json.loads(FROZEN.read_text())["chosen_detector"]
        self.model, self.columns = bundle["models"][name], bundle["columns"]
        self.version = bundle["versions"][name]

    def predict(self, window):
        x = pd.DataFrame(summary(np.asarray(window, float)[None])).astype("float32")[self.columns]
        p = self.model.proba(x)[0]
        label = CLASSES[int((p * self.model.weight).argmax())]
        chances = {CLASSES[c]: float(p[c]) for c in CLASSES}
        return {"class": label, "probability": chances[label], "probabilities": chances, "model_version": self.version}


if __name__ == "__main__":
    from approach_review import detector  # saved models must belong to the package and not to __main__
    {"train": detector.train, "test": detector.test}[sys.argv[1]]()
