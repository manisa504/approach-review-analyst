"""Gate 1 tests. They use the real NASA files and the trained detectors, and skip when those are absent."""
import json

import numpy as np
import pytest

from approach_review import audit, detector

needs_data = pytest.mark.skipif(not audit.WINDOWS.exists(), reason="NASA main file is not prepared")
needs_models = pytest.mark.skipif(not detector.MODELS.exists(), reason="Detectors are not trained")


@pytest.fixture(scope="module")
def windows():
    return np.array(np.load(audit.WINDOWS, mmap_mode="r")[np.linspace(0, 99836, 400).astype(int)])


@needs_data
def test_ac_03_rows_have_no_copies_and_no_faulty_aircraft():
    rows = detector.rows()
    assert {k: len(v) for k, v in rows.items()} == {"training": 71127, "validation": 12821, "test": 12217}
    meta = audit.load_meta()
    assert not any((meta.aircraft.iloc[v] == audit.FAULTY_AIRCRAFT).any() for v in rows.values())


@needs_data
def test_t003_faulty_aircraft_has_only_speed_high_labels_before_2003():
    meta = audit.load_meta()
    early = meta[meta.date < "2003-01-01"]
    share = (early.label == 1).groupby(early.aircraft).mean()
    assert share[audit.FAULTY_AIRCRAFT] == 1
    assert share.drop(audit.FAULTY_AIRCRAFT).max() < 0.2


@needs_data
def test_ac_03_features_match_direct_calculation(windows):
    f = detector.summary(windows)
    assert np.allclose(f["pitch_std"], windows[:, :, 14].std(axis=1))
    above_end = windows[:, :, 3] - windows[:, -1:, 3]
    second = np.abs(above_end - 1000).argmin(axis=1)
    assert np.allclose(f["airspeed_at_1000ft"], windows[np.arange(len(windows)), second, 4])
    assert not [n for n in f if "heading" in n or "course" in n]


def test_ac_03_scores_match_direct_count():
    truth = np.array([0, 0, 0, 1, 1, 2, 3, 3])
    guess = np.array([0, 1, 0, 1, 0, 2, 3, 2])
    s = detector.score(detector.confusion(truth, guess))
    assert s["speed_high"] == {"precision": 0.5, "recall": 0.5, "f1": 0.5}
    assert s["false_alarms_per_1000"] == 125
    assert s["macro_f1"] == pytest.approx((2 / 3 + 0.5 + 2 / 3 + 2 / 3) / 4)


@needs_models
@pytest.mark.parametrize("name", ["logistic_regression", "lightgbm"])
def test_fr_01_detector_returns_class_probability_and_version(windows, name):
    d = detector.Detector(name)
    one = d.predict(windows[7])
    assert one["class"] in audit.CLASSES.values()
    assert sum(one["probabilities"].values()) == pytest.approx(1)
    assert one["probability"] == one["probabilities"][one["class"]]
    assert one["model_version"] == json.loads(detector.FROZEN.read_text())["models"][name]["version"]


@needs_models
def test_t104_second_test_run_is_refused():
    if not detector.RESULT.exists():
        pytest.skip("The test split is not scored yet")
    with pytest.raises(SystemExit, match="already scored"):
        detector.test()
