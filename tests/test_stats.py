import random

import numpy as np
import pytest

from rapport.reproduce.stats import auroc, bootstrap, calibration_error, episode_weights, gain, holm, permutation_test


def test_the_weights_of_a_task_sum_to_its_length():
    assert episode_weights(7).sum() == pytest.approx(7)
    assert np.all(np.diff(episode_weights(7)) < 0)
    assert episode_weights(1).tolist() == [1]


def test_permutation_test_equals_its_definition():
    diff, rng = np.array([1.0, 2.0, -0.5, 0.0, 3.0]), random.Random(0)
    hits = 0
    for _ in range(500):
        flipped = sum(d if rng.random() < 0.5 else -d for d in diff) / 5
        hits += abs(flipped) >= abs(diff.mean()) - 1e-12
    assert permutation_test(diff, 500) == pytest.approx((hits + 1) / 501)


def test_bootstrap_covers_the_mean():
    diff = np.random.default_rng(0).normal(1, 1, 80)
    low, high = bootstrap(diff)
    assert low < diff.mean() < high and high - low == pytest.approx(4 * diff.std() / np.sqrt(80), rel=0.15)


def test_gain_and_holm():
    rng = np.random.default_rng(0)
    clear, weak, none = (gain(rng.normal(m, 1, 60)) for m in (1, 0.32, 0))
    assert clear.significant and str(clear).endswith("*") and clear.better > clear.worse
    adjusted = holm({"clear": clear, "weak": weak, "none": none, "missing": None})
    assert adjusted["missing"] is None
    assert adjusted["clear"].p_holm == pytest.approx(3 * clear.p)
    assert adjusted["weak"].p_holm >= weak.p and adjusted["none"].p_holm >= adjusted["weak"].p_holm


def test_auroc_and_calibration():
    wrong = np.array([True, True, False, False])
    assert auroc(wrong, np.array([0.9, 0.8, 0.2, 0.1])) == 1
    assert auroc(wrong, np.array([0.5, 0.5, 0.5, 0.5])) == 0.5
    assert calibration_error(np.array([1.0, 1, 1, 0]), np.full(4, 0.75)) == pytest.approx(0)
    assert calibration_error(np.array([0.0, 0]), np.array([1.0, 1.0])) == 1
