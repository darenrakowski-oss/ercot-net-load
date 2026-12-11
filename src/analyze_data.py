
"""
ERCOT Energy Grid Analytics (2021-2025)

Analyze hourly electricity demand, wind generation,
solar generation, net load, and evening ramp rates.

Data source: U.S. Energy Information Administration (EIA).
"""

import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


# Project configuration
PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "ercot.db"
OUTPUT_DIR = PROJECT_DIR / "outputs"

YEARS = range(2021, 2026)

DEMAND_COLOR = "#327DB5"
NET_LOAD_COLOR = "#0D9488"
WIND_COLOR = "#327DB5"
SOLAR_COLOR = "#F2AB27"
RAMP_COLOR = "#E86C32"


def load_data():
    """Load and combine hourly electricity data using SQL."""

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    query = """
    SELECT
        d.period_utc,
        d.period_local,
        d.value AS demand,
        s.value AS solar,
        w.value AS wind,
        d.value - s.value - w.value AS net_load
    FROM eia_hourly d
    INNER JOIN eia_hourly s
        ON d.period_utc = s.period_utc
    INNER JOIN eia_hourly w
        ON d.period_utc = w.period_utc
    WHERE d.series = 'demand'
        AND s.series = 'solar'
        AND w.series = 'wind'
    ORDER BY d.period_utc;
    """

    conn = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True,
    )

    try:
        df = pd.read_sql_query(query, conn)
    finally:
        conn.close()

    return df


def validate_data(df):
    """Validate the combined hourly dataset."""

    expected_hours = 43824

    required_columns = [
        "period_utc",
        "period_local",
        "demand",
        "solar",
        "wind",
        "net_load",
    ]

    missing_columns = set(required_columns) - set(df.columns)

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    if df.empty:
        raise ValueError("The dataset is empty.")

    missing_values = int(df[required_columns].isna().sum().sum())
    duplicate_hours = int(df["period_utc"].duplicated().sum())

    if missing_values > 0:
        raise ValueError("Missing values detected.")

    if duplicate_hours > 0:
        raise ValueError("Duplicate UTC timestamps detected.")

    actual_hours = pd.DatetimeIndex(
        pd.to_datetime(df["period_utc"], utc=True)
    )

    expected_timeline = pd.date_range(
        start="2021-01-01 00:00",
        end="2025-12-31 23:00",
        freq="h",
        tz="UTC",
    )

    if actual_hours.isna().any():
        raise ValueError("Invalid timestamps detected.")

    unexpected_hours = actual_hours.difference(expected_timeline)
    missing_hours = expected_timeline.difference(actual_hours)

    if len(unexpected_hours) > 0:
        raise ValueError("Unexpected timestamps detected.")

    calculated_net_load = (
        df["demand"] - df["solar"] - df["wind"]
    )

    if not (
        (df["net_load"] - calculated_net_load).abs() < 0.000001
    ).all():
        raise ValueError("Net load calculations are incorrect.")

    coverage = len(df) / expected_hours * 100

    print("\nDATA QUALITY REPORT")
    print("-" * 45)
    print(f"Expected hours:       {expected_hours:,}")
    print(f"Complete hours:       {len(df):,}")
    print(f"Excluded hours:       {len(missing_hours):,}")
    print(f"Missing values:       {missing_values:,}")
    print(f"Duplicate timestamps: {duplicate_hours:,}")
    print(f"Unexpected hours:     {len(unexpected_hours):,}")
    print(f"Analytical coverage:  {coverage:.4f}%")
    print("-" * 45)


def prepare_data(df):
    """Convert timestamps and create analytical fields."""

    df = df.copy()

    df["period_utc"] = pd.to_datetime(
        df["period_utc"],
        utc=True,
    )

    df["period_local"] = df["period_utc"].dt.tz_convert(
        "America/Chicago"
    )

    df["hour"] = df["period_local"].dt.hour
    df["year"] = df["period_local"].dt.year

    return df


def save_chart(filename):
    """Save the current chart as a high-resolution PNG."""

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / filename,
        dpi=300,
        bbox_inches="tight",
        facecolor="white",
    )


def plot_hourly_demand(df):
    """Compare average hourly electricity demand and net load."""

    hourly = df.groupby("hour")[
        ["demand", "net_load"]
    ].mean()

    plt.figure(figsize=(12, 6))

    plt.plot(
        hourly.index,
        hourly["demand"],
        label="Electricity Demand",
        color=DEMAND_COLOR,
        linewidth=2,
    )

    plt.plot(
        hourly.index,
        hourly["net_load"],
        label="Net Load",
        color=NET_LOAD_COLOR,
        linewidth=2,
    )

    plt.title(
        "ERCOT Average Hourly Demand vs. Net Load (2021-2025)"
    )
    plt.xlabel("Hour of Day (Central Time)")
    plt.ylabel("Average Power (MW)")
    plt.xticks(range(24))
    plt.legend()
    plt.grid(alpha=0.3)

    save_chart("hourly_demand.png")

    return hourly


def plot_annual_net_load(df):
    """Compare hourly net load profiles across reporting years."""

    annual_hourly = (
        df.groupby(["year", "hour"])["net_load"]
        .mean()
        .unstack("year")
    )

    plt.figure(figsize=(12, 6))

    for year in YEARS:
        plt.plot(
            annual_hourly.index,
            annual_hourly[year],
            label=str(year),
            linewidth=2,
        )

    plt.title("Evolution of ERCOT Net Load (2021-2025)")
    plt.xlabel("Hour of Day (Central Time)")
    plt.ylabel("Average Net Load (MW)")
    plt.xticks(range(24))
    plt.legend()
    plt.grid(alpha=0.3)

    save_chart("annual_net_load.png")

    return annual_hourly


def analyze_renewables(df):
    """Calculate annual wind and solar shares of electricity demand."""

    annual = df.groupby("year")[
        ["demand", "solar", "wind", "net_load"]
    ].sum()

    annual["solar_pct"] = (
        annual["solar"] / annual["demand"] * 100
    )

    annual["wind_pct"] = (
        annual["wind"] / annual["demand"] * 100
    )

    annual["renewable_pct"] = (
        annual["solar_pct"] + annual["wind_pct"]
    )

    annual = annual.loc[2021:2025]

    print("\nAnnual Renewable Energy Statistics:")
    print(annual.round(2).to_string())

    plt.figure(figsize=(12, 6))

    plt.bar(
        annual.index,
        annual["wind_pct"],
        label="Wind",
        color=WIND_COLOR,
    )

    plt.bar(
        annual.index,
        annual["solar_pct"],
        bottom=annual["wind_pct"],
        label="Solar",
        color=SOLAR_COLOR,
    )

    plt.title("ERCOT Wind and Solar Share of Demand (2021-2025)")
    plt.xlabel("Year")
    plt.ylabel("Share of Electricity Demand (%)")
    plt.xticks(list(YEARS))
    plt.legend()
    plt.grid(axis="y", alpha=0.3)

    save_chart("renewable_penetration.png")

    return annual


def analyze_evening_ramp(annual_hourly):
    """Calculate average net load ramp rates from 4 PM to 8 PM."""

    ramp = annual_hourly.loc[20] - annual_hourly.loc[16]

    ramp = ramp.loc[2021:2025]

    ramp_rate = ramp / 4

    print("\nEvening Net Load Increase (MW):")
    print(ramp.round(2))

    print("\nAverage Evening Ramp Rate (MW/hour):")
    print(ramp_rate.round(2))

    plt.figure(figsize=(10, 6))

    bars = plt.bar(
        ramp_rate.index,
        ramp_rate.values,
        color=RAMP_COLOR,
    )

    plt.bar_label(
        bars,
        labels=[f"{value:,.0f}" for value in ramp_rate],
        padding=4,
    )

    plt.title("ERCOT Evening Ramp Rate (2021-2025)")
    plt.xlabel("Year")
    plt.ylabel("Average Ramp Rate (MW/hour)")
    plt.xticks(list(YEARS))
    plt.grid(axis="y", alpha=0.3)
    plt.margins(y=0.15)

    save_chart("evening_ramp.png")

    return ramp_rate


def main():
    """Run the complete ERCOT analysis pipeline."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load, validate, and prepare the data
    df = load_data()
    validate_data(df)
    df = prepare_data(df)

    # Export complete dataset for Power BI
    df.to_csv(
        OUTPUT_DIR / "ercot_hourly.csv",
        index=False,
    )

    print("\nSample Data:")
    print(df.head())

    print("\nSummary Statistics:")
    print(
        df[["demand", "solar", "wind", "net_load"]]
        .describe()
        .round(2)
    )

    # Match Power BI's local reporting-year filter
    reporting_df = df[df["year"].isin(YEARS)].copy()

    print(f"\nReporting hours: {len(reporting_df):,}")

    # Generate analytical visualizations
    plot_hourly_demand(reporting_df)

    annual_hourly = plot_annual_net_load(reporting_df)

    analyze_renewables(reporting_df)

    analyze_evening_ramp(annual_hourly)

    print("\nANALYSIS COMPLETE")
    print(f"Outputs saved to: {OUTPUT_DIR}")

    plt.show()


if __name__ == "__main__":
    main()
