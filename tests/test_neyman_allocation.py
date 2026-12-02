
import numpy as np

from src.config import TOTAL_SAMPLE
from src.data_processing import load_data, validate_data
from src.neyman_allocation import neyman_allocation
from src.statistical_precision import (
    get_stratum_statistics,
    stratified_variance,
)


def test_dataset():
    df = load_data()
    assert validate_data(df)
    assert df.shape == (1000, 22)
    assert df.isna().sum().sum() == 0


def test_total_sample():
    targets = neyman_allocation(load_data())
    assert targets["Neyman_Sample"].sum() == TOTAL_SAMPLE


def test_neyman_targets():
    targets = neyman_allocation(load_data())

    allocation = dict(
        zip(targets["Stratum"], targets["Neyman_Sample"])
    )

    assert allocation == {
        "Rural": 59,
        "Semi-Urban": 56,
        "Urban": 185,
    }


def test_sample_bounds():
    targets = neyman_allocation(load_data())

    assert (targets["Neyman_Sample"] > 0).all()

    assert (
        targets["Neyman_Sample"] <= targets["Population"]
    ).all()


def test_benchmark_variance():
    df = load_data()
    targets = neyman_allocation(df)
    stats = get_stratum_statistics(df)

    allocation = dict(
        zip(targets["Stratum"], targets["Neyman_Sample"])
    )

    variance = stratified_variance(allocation, stats)

    assert np.isclose(
        variance, 752660.9363, atol=0.01, rtol=0
    )
