
# ERCOT Energy Grid Analytics

An analysis of electricity demand, wind and solar generation,
and changes in the Texas power grid from 2021 to 2025.

The project examines changes in daily net load patterns,
renewable generation, and evening ramp rates using hourly
electricity data from the EIA.

## Dashboard

![ERCOT Dashboard](dashboard.png)

The Power BI dashboard includes:

- Peak and average electricity demand
- Average net load
- Wind and solar share of electricity demand
- Changes in the ERCOT duck curve
- Evening ramp rates
- Interactive year filters

## Tools Used

- Python
- SQL and SQLite
- Pandas
- Matplotlib
- Power BI and DAX
- Jupyter Notebook
- REST API
- Pytest
- Git

## Data Pipeline

Hourly electricity data is collected from the EIA API,
validated, and stored in a SQLite database.

SQL and Python are used to combine and analyze the data.
The processed data is then exported to Power BI.

```mermaid
flowchart TD
    A[EIA API] --> B[Python Data Extraction]
    B --> C[Data Validation]
    C --> D[SQLite Database]
    D --> E[SQL and Pandas]
    E --> F[Python Visualizations]
    E --> G[CSV Export]
    G --> H[Power BI Dashboard]
```

The extraction script includes API pagination, retry handling,
duplicate detection, and database transactions.

## Data

The data comes from the U.S. Energy Information
Administration (EIA) Open Data API.

| Metric | Value |
|---|---:|
| Region | ERCOT |
| Period | 2021–2025 UTC |
| Frequency | Hourly |
| Raw records | 131,419 |
| Expected hours | 43,824 |
| Complete hours | 43,795 |
| Excluded hours | 29 |
| Data coverage | 99.93% |

### Data Quality

| Series | Records | Missing Hours |
|---|---:|---:|
| Demand | 43,823 | 1 |
| Solar | 43,796 | 28 |
| Wind | 43,800 | 24 |

Missing observations were investigated in a separate
Jupyter notebook.

Solar and wind both had a 24-hour data gap in December
2025. After accounting for overlapping gaps, 29 unique
hours were excluded from the analysis.

Only hours with complete demand, wind, and solar data
were included. Missing values were not replaced with zeros.

## Analysis

### Electricity Demand and Net Load

Net load is the amount of electricity demand remaining
after subtracting wind and solar generation.

Net Load = Demand - Wind - Solar

![Hourly Demand](outputs/hourly_demand.png)

Electricity demand generally peaks in the late afternoon,
while net load peaks later in the evening as solar
generation declines.

### Wind and Solar Generation

Observed solar generation increased by approximately 343%
between 2021 and 2025.

Wind remained relatively stable as a percentage of
electricity demand, while solar accounted for most of
the increase in the combined wind and solar share.

| Year | Solar Share | Wind Share | Combined Share |
|---|---:|---:|---:|
| 2021 | 3.88% | 24.32% | 28.20% |
| 2022 | 5.50% | 24.94% | 30.43% |
| 2023 | 7.13% | 24.17% | 31.30% |
| 2024 | 10.30% | 24.09% | 34.39% |
| 2025 | 13.87% | 23.58% | 37.45% |

Shares are calculated relative to observed electricity demand.

![Wind and Solar](outputs/renewable_penetration.png)

### The ERCOT Duck Curve

The duck curve shows how net load changes throughout
the day.

Between 2021 and 2025, the ERCOT net load profile developed
a deeper daytime trough and a steeper evening increase,
consistent with growing solar generation.

![Duck Curve](outputs/annual_net_load.png)

### Evening Ramp Rates

The evening ramp rate measures the increase in average
net load between 4 PM and 8 PM Central Time.

Ramp Rate = (8 PM Net Load - 4 PM Net Load) / 4

| Year | Average Ramp Rate (MW/h) |
|---|---:|
| 2021 | 181 |
| 2022 | 779 |
| 2023 | 1,141 |
| 2024 | 2,127 |
| 2025 | 3,172 |

![Evening Ramp](outputs/evening_ramp.png)

The average evening ramp rate was approximately 17.5 times
higher in 2025 than in 2021.

This highlights the importance of energy storage,
flexible power generation, and balancing electricity
supply and demand as solar generation continues to grow.

## Project Structure

```text
ercot-net-load/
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

The SQLite database and processed CSV are generated
when the project is run locally.

## Running the Project

### 1. Clone the repository

```powershell
git clone https://github.com/darenrakowski-oss/ercot-net-load.git
cd ercot-net-load
```

### 2. Set up the Python environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Set up the EIA API key

A free API key can be obtained from:

https://www.eia.gov/opendata/

Set the API key as an environment variable:

```powershell
$env:EIA_API_KEY="YOUR_API_KEY"
```

### 4. Download the data

```powershell
python src/pull_data.py
```

This creates the SQLite database in the data folder.

### 5. Run the analysis

```powershell
python src/analyze_data.py
```

This generates four charts and a processed CSV file
in the outputs folder.

### 6. Open the Power BI dashboard

Open ERCOT_Energy_Analytics.pbix in Power BI Desktop.

Update the CSV source path in Power Query to point to
your local outputs/ercot_hourly.csv file and refresh
the dashboard.

## Testing

The project includes 11 automated tests covering:

- Dataset availability
- Required columns
- Missing values
- Duplicate timestamps
- Net load calculations
- Data coverage
- Timestamp ranges
- Time zone conversions
- Valid hourly values
- Data validation
- Evening ramp rate arithmetic

Run the tests after downloading the data:

```powershell
python -m pytest tests/ -v
```

Local test results: 11 passed.

## Limitations

- Hours with incomplete data were excluded.
- Data was collected in UTC and converted to Central Time.
- The first six UTC observations fall in local year 2020
  and are excluded from local-year reporting.
- The final six local hours of 2025 are outside the
  extraction window.
- Annual totals are based on available observations.
- Electricity prices, transmission constraints, and
  battery dispatch are not included in the analysis.
- The observed trends do not establish causation.

## Data Source

U.S. Energy Information Administration (EIA)

https://www.eia.gov/opendata/
