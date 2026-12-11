
# ERCOT Energy Grid Analytics

An end-to-end data analytics project examining electricity
demand, renewable energy generation, and evolving grid
flexibility requirements across the Texas electricity market
from 2021 to 2025.

## Project Overview

The rapid expansion of renewable energy has changed how
electricity grids balance supply and demand throughout the day.

This project analyzes historical ERCOT electricity data to
evaluate how increasing wind and solar generation has affected
net load patterns, renewable energy penetration, and evening
ramping requirements.

## Power BI Dashboard

![ERCOT Energy Analytics Dashboard](dashboard.png)

The interactive dashboard includes:

- Peak electricity demand
- Average electricity demand
- Average net load
- Wind and solar share of electricity demand
- Historical duck curve evolution
- Evening net load ramp rates
- Interactive reporting-year filters

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data extraction and transformation |
| REST API | EIA electricity data ingestion |
| SQLite | Relational data storage |
| SQL | Data joins and analytical transformations |
| Pandas | Data manipulation and aggregation |
| Matplotlib | Analytical visualizations |
| Jupyter | Exploratory analysis and data validation |
| Power BI | Interactive business intelligence dashboard |
| DAX | Dynamic analytical measures |
| Pytest | Automated testing |
| Git | Version control |

## Data Pipeline

```mermaid
flowchart TD
    A[EIA REST API] --> B[Python Extraction]
    B --> C[Data Validation]
    C --> D[SQLite Database]
    D --> E[SQL Transformations]
    E --> F[Pandas Analysis]
    F --> G[Matplotlib Visualizations]
    F --> H[Processed CSV]
    H --> I[Power BI Dashboard]
```

The extraction pipeline includes API pagination, retry
handling, duplicate detection, timestamp validation,
and transactional database loading.

## Dataset

Source: U.S. Energy Information Administration (EIA)
Open Data API v2.

- Region: ERCOT
- Frequency: Hourly
- Period: January 2021 through December 2025 (UTC)
- Raw records: 131,419
- Expected analytical hours: 43,824
- Complete analytical hours: 43,795
- Excluded incomplete hours: 29
- Analytical coverage: 99.9338%

### Data Quality

| Series | Expected | Retrieved | Completeness |
|---|---:|---:|---:|
| Demand | 43,824 | 43,823 | 99.998% |
| Solar | 43,824 | 43,796 | 99.936% |
| Wind | 43,824 | 43,800 | 99.945% |

Missing observations were investigated using a dedicated
Jupyter notebook.

Only hours containing complete demand, wind, and solar
observations were included in the net load analysis.
Missing generation observations were not replaced with zero.

## Analytical Methodology

### Net Load

Net load represents electricity demand remaining after
subtracting wind and solar generation.

Net Load = Electricity Demand - Solar Generation - Wind Generation

### Wind and Solar Penetration

Wind and solar generation were calculated as a percentage
of total observed electricity demand.

### Evening Ramp Rate

The average evening ramp rate measures the change in the
annual average hourly net load profile between 4 PM and
8 PM Central Time.

Ramp Rate = (8 PM Net Load - 4 PM Net Load) / 4

## Key Findings

### 1. Rapid Solar Generation Growth

Observed solar generation increased by approximately 343%
between 2021 and 2025, more than quadrupling over the period.

### 2. Increasing Wind and Solar Penetration

Combined wind and solar generation increased from the
equivalent of 28.20% of electricity demand in 2021 to
37.45% in 2025.

| Year | Solar Share | Wind Share | Combined Share |
|---|---:|---:|---:|
| 2021 | 3.88% | 24.32% | 28.20% |
| 2022 | 5.50% | 24.94% | 30.43% |
| 2023 | 7.13% | 24.17% | 31.30% |
| 2024 | 10.30% | 24.09% | 34.39% |
| 2025 | 13.87% | 23.58% | 37.45% |

### 3. Evolution of the Duck Curve

![Historical Net Load](outputs/annual_net_load.png)

The historical net load profiles show a progressively
deeper daytime trough and stronger evening ramp,
consistent with increasing solar penetration.

### 4. Increasing Evening Ramp Requirements

![Evening Ramp Rate](outputs/evening_ramp.png)

The average evening net load ramp rate increased
approximately eighteenfold between 2021 and 2025.

These findings illustrate the increasing importance
of flexible generation, energy storage, and demand-side
management.

## Additional Visualizations

### Electricity Demand vs. Net Load

![Hourly Demand](outputs/hourly_demand.png)

### Renewable Energy Penetration

![Renewable Penetration](outputs/renewable_penetration.png)

## Project Structure

```text
ercot-net-load/
├── data/
├── notebooks/
│   └── 01_data_quality.ipynb
├── outputs/
│   ├── annual_net_load.png
│   ├── evening_ramp.png
│   ├── hourly_demand.png
│   └── renewable_penetration.png
├── src/
│   ├── pull_data.py
│   └── analyze_data.py
├── tests/
│   └── test_data_quality.py
├── ERCOT_Energy_Analytics.pbix
├── dashboard.png
├── requirements.txt
├── .gitignore
└── README.md
```

## Getting Started

### 1. Create a virtual environment

```powershell
python -m venv venv
venv\Scripts\activate
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure the EIA API key

Register for a free API key at:

https://www.eia.gov/opendata/

Set the environment variable in PowerShell:

```powershell
$env:EIA_API_KEY="YOUR_API_KEY"
```

### 4. Extract the data

```powershell
python src/pull_data.py
```

### 5. Run the analysis

```powershell
python src/analyze_data.py
```

This generates the SQLite-derived analytical dataset,
visualizations, and processed CSV used by Power BI.

### 6. Open the Power BI dashboard

Open ERCOT_Energy_Analytics.pbix in Power BI Desktop.

Update the CSV source path in Power Query to point to
outputs/ercot_hourly.csv in your local project directory,
then refresh the report.

## Automated Testing

Run the automated tests after generating the database:

```powershell
python -m pytest tests/ -v
```

The test suite checks:

- Dataset availability
- Required columns
- Missing values
- Duplicate timestamps
- Net load calculations
- Data coverage
- Timestamp ranges
- Time zone conversions
- Valid hourly values
- Data validation execution
- Evening ramp arithmetic

Local test results: 11 passed.

## Limitations

- Incomplete hourly observations are excluded.
- The extraction window uses UTC calendar years, while
  reporting uses Central Time.
- The final six local hours of 2025 are outside the
  extraction window.
- Annual energy totals represent available observations.
- Historical associations do not establish causation.
- The analysis does not explicitly model electricity prices,
  transmission constraints, or battery dispatch.

## Data Source

U.S. Energy Information Administration (EIA)

https://www.eia.gov/opendata/
