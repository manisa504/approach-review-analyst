"""Gate 0 tests. They use the real NASA files and skip when the files are absent. No data is made up."""
import json

import numpy as np
import pytest

from approach_review import audit

needs_meta = pytest.mark.skipif(not audit.META.exists(), reason="NASA metadata CSV is not downloaded")
needs_data = pytest.mark.skipif(not audit.WINDOWS.exists(), reason="NASA main file is not prepared")


@pytest.fixture(scope="module")
def meta():
    return audit.load_meta()


# The file is sorted by class, so the test rows are spread across it to include every class.
ROWS = np.linspace(0, 99836, 1500).astype(int)


@pytest.fixture(scope="module")
def block():
    return np.array(np.load(audit.WINDOWS, mmap_mode="r")[ROWS])


@needs_meta
def test_t003_record_parses_into_aircraft_and_date(meta):
    first = meta.iloc[0]
    assert (first.aircraft, str(first.date)) == ("652", "2001-01-12 09:16:00")
    assert meta.date.notna().all()


@needs_meta
def test_t003_class_counts_match_the_approved_plan(meta):
    assert meta.label.value_counts().to_dict() == {0: 89663, 1: 7013, 2: 2207, 3: 954}


@needs_meta
def test_t005_parts_are_separate_in_time_and_cover_every_row(meta):
    assert meta.part.value_counts().to_dict() == {
        "training": 73413, "test": 12219, "validation": 13066, "excluded": 1139}
    span = meta.groupby("part").date.agg(["min", "max"])
    order = ["training", "validation", "test"]
    for early, late in zip(order, order[1:]):
        assert span.loc[early, "max"] < span.loc[late, "min"]


@needs_meta
def test_t005_no_flight_record_is_in_two_parts(meta):
    assert meta.groupby("flight_record").part.nunique().max() == 1


@needs_data
def test_t005_no_exact_copy_of_a_window_crosses_the_split(meta):
    report = json.loads(audit.REPORT.read_text())
    assert report["duplicates"]["pairs_across_training_validation_and_test"] == 0
    assert report["duplicates"]["pairs_with_a_2009_or_2010_date_and_an_earlier_copy"] == 91


@needs_data
def test_t003_labels_in_the_main_file_match_the_csv(meta):
    assert np.array_equal(np.load(audit.LABELS).ravel().astype(int), meta.label.to_numpy())


@needs_data
def test_t003_quality_counts_match_a_direct_count(block):
    q = audit.quality(block)
    assert q["nonfinite"].sum() == (~np.isfinite(block)).sum()
    assert q["flat"][:, 4].sum() == sum(len(set(row)) == 1 for row in block[:, :, 4])


@needs_data
def test_t004_features_match_direct_calculation(block):
    f = audit.features(block)
    assert np.allclose(f["airspeed_max_all"], block[:, :, 4].max(axis=1))
    third = np.sort(block[:, -40:, 9], axis=1)[:, -5]
    assert np.allclose(f["glideslope_held_above_5s_last40"], third)
    assert len({len(v) for v in f.values()}) == 1


@needs_data
@pytest.mark.parametrize("above", [True, False])
def test_t004_best_limit_equals_brute_force(meta, block, above):
    x = audit.features(block)["airspeed_max_all"]
    y = meta.label.to_numpy()[ROWS] == 1
    assert y.sum() > 50
    limit, f1 = audit.best_limit(x, y, above)
    brute = max(audit.f1(y, (x >= v) if above else (x <= v)) for v in np.unique(x))
    assert f1 == pytest.approx(brute)
    assert audit.f1(y, (x >= limit) if above else (x <= limit)) == pytest.approx(f1)


def test_t004_answer_uses_the_limits_fixed_in_the_plan():
    assert [audit.answer(v) for v in (0.95, 0.949, 0.80, 0.799)] == ["yes", "partly", "partly", "no"]
