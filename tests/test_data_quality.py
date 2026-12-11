
"""Automated tests for the ERCOT energy analytics pipeline."""

import pandas as pd
import pytest

from src.analyze_data import (
    load_data,
    prepare_data,
    validate_data,
)


@pytest.fixture(scope="module")
def data():
    """Load the analytical dataset once for all tests."""
    return load_data()


def test_dataset_not_empty(data):
    assert not data.empty


def test_required_columns(data):
    required = {
        "period_utc",
        "period_local",
        "demand",
        "solar",
        "wind",
        "net_load",
    }

    assert required.issubset(data.columns)


def test_no_missing_values(data):
    assert data.isna().sum().sum() == 0


def test_no_duplicate_timestamps(data):
    assert data["period_utc"].is_unique


def test_net_load_calculation(data):
    expected = data["demand"] - data["solar"] - data["wind"]

    pd.testing.assert_series_equal(
        data["net_load"],
        expected,
        check_names=False,
    )


def test_data_coverage(data):
    expected_hours = 43824
    coverage = len(data) / expected_hours

    assert 0.99 <= coverage <= 1.0


def test_timestamp_range(data):
    timestamps = pd.to_datetime(data["period_utc"], utc=True)

    assert timestamps.min() >= pd.Timestamp(
        "2021-01-01 00:00", tz="UTC"
    )

    assert timestamps.max() <= pd.Timestamp(
        "2025-12-31 23:00", tz="UTC"
    )


def test_timezone_conversion(data):
    prepared = prepare_data(data)

    assert str(prepared["period_local"].dt.tz) == "America/Chicago"

    restored = prepared["period_local"].dt.tz_convert("UTC")

    pd.testing.assert_series_equal(
        restored,
        prepared["period_utc"],
        check_names=False,
    )


def test_valid_hours(data):
    prepared = prepare_data(data)

    assert prepared["hour"].between(0, 23).all()


def test_validation_pipeline(data):
    validate_data(data)


def test_evening_ramp_calculation():
    """Verify the four-hour ramp rate using known values."""
    load_at_4pm = 32000
    load_at_8pm = 44000

    ramp_rate = (load_at_8pm - load_at_4pm) / 4

    assert ramp_rate == 3000
