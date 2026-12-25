# MENA Electricity, 2004-2024

A reproducible data pipeline and Streamlit dashboard comparing electricity generation, mix, consumption and prices
across 19 Middle East and North Africa countries.

## Highlights
- 399 country-years, plus a long energy-mix table with 3,465 rows.
- Two independent downloads cross-checked: 399 matched rows, mean difference 1.04%,
  13 rows above 5%.
- Offline re-runs from hashed raw snapshots, automated validation checks and a full cleaning change log.

## Quick start (Python 3.12+)
```bash
pip install -r requirements.txt

# first time only: needs a free EIA key (https://www.eia.gov/opendata/)
export EIA_API_KEY=your_key            # PowerShell: $env:EIA_API_KEY="your_key"
export CONTACT_EMAIL=you@example.com   # sent in the scraper User-Agent
python -m src.pipeline --download

python -m src.pipeline                 # later runs, offline
streamlit run app.py                   # dashboard
python -m unittest discover tests
```

## Data sources
| Source | Used for |
|---|---|
| [Our World in Data energy](https://github.com/owid/energy-data) | generation, demand, shares |
| [US EIA international API](https://www.eia.gov/opendata/) | cross-check, capacity |
| Wikipedia "Electricity sector in ..." pages (CC BY-SA) | capacity and energy candidates (unverified) |
| [KAPSARC](https://datasource.kapsarc.org) | Saudi residential tariffs |
| [Ember](https://ember-energy.org/data/yearly-electricity-data/) (CC BY 4.0) | tracing a number to its publisher |

## Pipeline
`ingest -> discovery -> clean -> scrape -> transform -> integrate -> validate -> visualize -> publish` (all in `src/`).

## Key decisions
- Regional totals are removed by keeping only a reference list of ISO3 codes.
- Energy is converted to TWh through one table; unknown units are rejected, not guessed.
- Only internal gaps of up to 2 years are interpolated; missing is never turned into zero in the data.
- Dropped rows are saved with a reason in `data/rejected/`.

## Results
### Egypt: electricity generation shares by source
![](reports/figures/01_egypt_mix_area.png)

In 2024 the largest source was gas (81.3%); in 2004 it was gas (75.8%).

### Electricity use per person by country
![](reports/figures/02_per_person_lines.png)

In 2024 Bahrain used the most per person (23,919 kWh) and Yemen the least (129 kWh).

### OWID vs EIA: mean difference by country
![](reports/figures/03_source_difference.png)

Saudi Arabia has the largest mean gap (3.71%); the median country is at 0.50%.

### Missing values per column, before and after cleaning
![](reports/figures/04_missing_before_after.png)

Average missingness falls from 19.6% to 1.6%, mainly because the reference-list filter removes areas with sparse data (not because values were invented).

### Electricity generation before and after cleaning
![](reports/figures/05_generation_before_after.png)

The raw maximum is 30,930 TWh (a regional or World row); the cleaned maximum is 455 TWh.

### OWID-EIA merge: matched and one-source rows
![](reports/figures/06_merge_status.png)

399 rows matched, 0 only in OWID, 0 only in EIA.

## Limitations
- OWID and EIA may share upstream data, so agreement is not proof of accuracy.
- Wikipedia values are unverified and are not merged into the main dataset.
- Prices cover Saudi Arabia only, and the unit denominator is not documented.
- Some mix components are missing for some countries, so their 100% check is partial.

## More detail
See `reports/` (findings, source comparison, data quality, validation) and `data/final/data_dictionary.csv`.
