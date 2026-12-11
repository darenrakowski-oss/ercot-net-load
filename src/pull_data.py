"""Extract hourly ERCOT energy data from the EIA API into SQLite."""

import argparse
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, quote_plus

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Project configuration
PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "data" / "ercot.db"

BASE_URL = "https://api.eia.gov/v2"
RESPONDENT = "ERCO"

START = "2021-01-01T00"
END = "2025-12-31T23"

PAGE_SIZE = 5000
REQUEST_TIMEOUT = 60
REQUEST_DELAY = 0.5

QUERIES = [
    ("demand", "electricity/rto/region-data", {"type": "D"}),
    ("solar", "electricity/rto/fuel-type-data", {"fueltype": "SUN"}),
    ("wind", "electricity/rto/fuel-type-data", {"fueltype": "WND"}),
]


def get_api_key():
    """Retrieve the EIA API key from the environment."""

    key = os.getenv("EIA_API_KEY", "").strip()

    if not key:
        raise RuntimeError("EIA_API_KEY is not set.")

    return key


def create_session():
    """Create an HTTP session with automatic retries."""

    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )

    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))

    return session


def fetch_page(session, route, facets, offset, length, key):
    """Retrieve one page of hourly records from the EIA API."""

    params = {
        "api_key": key,
        "frequency": "hourly",
        "data[0]": "value",
        "facets[respondent][]": RESPONDENT,
        "start": START,
        "end": END,
        "sort[0][column]": "period",
        "sort[0][direction]": "asc",
        "offset": offset,
        "length": length,
    }

    for name, value in facets.items():
        params[f"facets[{name}][]"] = value

    try:
        response = session.get(
            f"{BASE_URL}/{route}/data/",
            params=params,
            timeout=REQUEST_TIMEOUT,
        )

    except requests.RequestException as error:
        raise RuntimeError(
            f"EIA API request failed ({type(error).__name__})."
        ) from None

    if response.status_code != 200:
        detail = response.text

        for secret in (key, quote(key, safe=""), quote_plus(key)):
            detail = detail.replace(secret, "[REDACTED]")

        raise RuntimeError(
            f"EIA API returned HTTP {response.status_code}: " f"{detail[:300]}"
        )

    try:
        payload = response.json()
        data = payload["response"]["data"]

    except (ValueError, KeyError, TypeError):
        raise RuntimeError("Unexpected EIA API response.") from None

    if not isinstance(data, list):
        raise RuntimeError("EIA API returned an invalid data format.")

    return data


def fetch_series(session, series, route, facets, key):
    """Retrieve all pages for an energy series."""

    all_rows = []
    offset = 0

    while True:
        batch = fetch_page(
            session,
            route,
            facets,
            offset,
            PAGE_SIZE,
            key,
        )

        if not batch:
            break

        all_rows.extend(batch)

        print(f"{series}: {len(all_rows):,} rows retrieved")

        if len(batch) < PAGE_SIZE:
            break

        offset += len(batch)
        time.sleep(REQUEST_DELAY)

    if not all_rows:
        raise RuntimeError(f"No records returned for {series}.")

    return all_rows


def to_frame(series, rows):
    """Normalize timestamps and energy measurements."""

    raw = pd.DataFrame(rows)

    required_columns = {"period", "value"}

    if not required_columns.issubset(raw.columns):
        raise ValueError(f"Required API columns missing for {series}.")

    utc = pd.to_datetime(
        raw["period"],
        format="%Y-%m-%dT%H",
        utc=True,
    )

    local = utc.dt.tz_convert("America/Chicago")

    return pd.DataFrame(
        {
            "period_utc": utc.dt.strftime("%Y-%m-%d %H:00"),
            "period_local": local.dt.strftime("%Y-%m-%d %H:00"),
            "series": series,
            "value": pd.to_numeric(
                raw["value"],
                errors="coerce",
            ),
        }
    )


def validate_series(df, series):
    """Validate timestamps, duplicate records, and missing values."""

    expected = pd.date_range(
        start=pd.Timestamp(START, tz="UTC"),
        end=pd.Timestamp(END, tz="UTC"),
        freq="h",
    )

    actual = pd.DatetimeIndex(pd.to_datetime(df["period_utc"], utc=True))

    duplicates = int(actual.duplicated().sum())
    null_values = int(df["value"].isna().sum())
    null_timestamps = int(actual.isna().sum())

    missing_hours = len(expected.difference(actual))
    unexpected_hours = len(actual.difference(expected))

    completeness = len(expected.intersection(actual)) / len(expected) * 100

    print(f"\n{series.upper()} DATA QUALITY")
    print("-" * 40)
    print(f"Expected hours:    {len(expected):,}")
    print(f"Retrieved rows:    {len(df):,}")
    print(f"Missing hours:     {missing_hours:,}")
    print(f"Missing values:    {null_values:,}")
    print(f"Missing timestamps:{null_timestamps:>6,}")
    print(f"Duplicate records: {duplicates:,}")
    print(f"Unexpected hours:  {unexpected_hours:,}")
    print(f"Completeness:      {completeness:.3f}%")

    if duplicates or null_values or null_timestamps or unexpected_hours:
        raise ValueError(f"Data validation failed for {series}.")


def save_database(frames):
    """Store all validated series in a single database transaction."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    start = pd.Timestamp(START).strftime("%Y-%m-%d %H:00")
    end = pd.Timestamp(END).strftime("%Y-%m-%d %H:00")

    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute("BEGIN")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS eia_hourly (
                    period_utc TEXT NOT NULL,
                    period_local TEXT NOT NULL,
                    series TEXT NOT NULL,
                    value REAL NOT NULL,
                    PRIMARY KEY (period_utc, series)
                )
                """)

            for df in frames:
                series = df["series"].iloc[0]

                conn.execute(
                    """
                    DELETE FROM eia_hourly
                    WHERE series = ?
                      AND period_utc BETWEEN ? AND ?
                    """,
                    (series, start, end),
                )

                conn.executemany(
                    """
                    INSERT INTO eia_hourly (
                        period_utc,
                        period_local,
                        series,
                        value
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    df[
                        [
                            "period_utc",
                            "period_local",
                            "series",
                            "value",
                        ]
                    ].itertuples(index=False, name=None),
                )

    print(f"\nDatabase saved: {DB_PATH}")


def check_api(session, key):
    """Test API connectivity and verify sample records."""

    for series, route, facets in QUERIES:
        rows = fetch_page(
            session,
            route,
            facets,
            offset=0,
            length=5,
            key=key,
        )

        if not rows:
            raise RuntimeError(f"No sample records for {series}.")

        print(f"\n{series.upper()} API CHECK")
        print("-" * 40)
        print(to_frame(series, rows).to_string(index=False))


def pull_all(session, key):
    """Run the complete data extraction and storage pipeline."""

    frames = []

    for series, route, facets in QUERIES:
        print(f"\nDownloading {series} data...")

        rows = fetch_series(
            session,
            series,
            route,
            facets,
            key,
        )

        df = to_frame(series, rows)
        validate_series(df, series)
        frames.append(df)

    save_database(frames)

    total_rows = sum(len(df) for df in frames)

    print("\nEXTRACTION COMPLETE")
    print("-" * 40)
    print(f"Total records saved: {total_rows:,}")


def main():
    """Run the requested command-line operation."""

    parser = argparse.ArgumentParser(description="Extract hourly ERCOT energy data.")

    parser.add_argument(
        "mode",
        nargs="?",
        choices=["check", "pull"],
        default="pull",
        help="Test the API or download the complete dataset.",
    )

    args = parser.parse_args()

    try:
        key = get_api_key()

        with create_session() as session:
            if args.mode == "check":
                check_api(session, key)
            else:
                pull_all(session, key)

    except (RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
