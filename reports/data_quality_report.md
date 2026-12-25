# Data quality report

## Row counts

| source | raw | used | rejected |
|---|---|---|---|
| OWID | 23377 | 399 | 22978 |
| EIA | 399 | 399 | 0 |
| Wikipedia | 505 | 363 | 142 |
| KAPSARC | 2750 | 20 | 2730 |


## Missingness (%)

| column | raw OWID rows (all areas) | cleaned MENA panel |
|---|---|---|
| electricity_generation_twh | 16.73 | 0.0 |
| renewables_electricity_twh | 16.73 | 0.0 |
| low_carbon_electricity_twh | 16.73 | 0.0 |
| renewables_share_elec | 17.08 | 0.0 |
| low_carbon_share_elec | 17.08 | 0.0 |
| solar_share_elec | 17.13 | 0.0 |
| other_renewables_share_elec | 17.34 | 0.0 |
| fossil_electricity_twh | 18.07 | 0.0 |
| hydro_share_elec | 18.32 | 10.53 |
| fossil_share_elec | 18.41 | 0.0 |
| oil_share_elec | 18.43 | 0.0 |
| nuclear_share_elec | 19.18 | 0.0 |
| wind_share_elec | 19.32 | 0.0 |
| coal_share_elec | 19.49 | 0.0 |
| gas_share_elec | 20.76 | 0.0 |
| electricity_demand_twh | 21.06 | 0.0 |
| biofuel_share_elec | 21.84 | 0.0 |
| population | 23.38 | 0.0 |
| electricity_generation_per_capita_kwh | 25.06 | 0.0 |
| other_renewables_share_elec_exc_biofuel | 29.9 | 21.05 |


## Duplicates
Duplicate (iso3, year) rows in the final panel: 0.


## Ranges

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| year | 399.0 | 2014.0 | 6.06 | 2004.0 | 2009.0 | 2014.0 | 2019.0 | 2024.0 |
| electricity_generation_twh | 399.0 | 85.57 | 98.38 | 2.92 | 21.28 | 40.38 | 108.1 | 454.64 |
| electricity_demand_twh | 399.0 | 85.61 | 97.87 | 2.92 | 21.7 | 41.0 | 108.08 | 454.59 |
| fossil_electricity_twh | 399.0 | 77.99 | 88.6 | 2.38 | 20.22 | 38.1 | 101.28 | 444.82 |
| renewables_electricity_twh | 399.0 | 7.14 | 20.21 | 0.0 | 0.02 | 0.59 | 4.25 | 155.65 |
| low_carbon_electricity_twh | 399.0 | 7.59 | 20.62 | 0.0 | 0.02 | 0.59 | 4.25 | 155.65 |
| electricity_generation_per_capita_kwh | 399.0 | 6426.53 | 6533.61 | 78.62 | 1692.65 | 3184.83 | 9294.45 | 23871.2 |
| population | 399.0 | 26601450.89 | 28907018.68 | 773341.0 | 5740068.5 | 11439220.0 | 35987313.5 | 116538256.0 |
| fossil_share_elec | 399.0 | 94.06 | 8.98 | 54.39 | 91.4 | 98.26 | 99.97 | 100.0 |
| renewables_share_elec | 399.0 | 5.72 | 8.78 | 0.0 | 0.03 | 1.74 | 8.46 | 45.61 |
| low_carbon_share_elec | 399.0 | 5.94 | 8.98 | 0.0 | 0.03 | 1.74 | 8.6 | 45.61 |
| coal_share_elec | 399.0 | 7.16 | 17.85 | 0.0 | 0.0 | 0.0 | 0.0 | 77.18 |
| oil_share_elec | 399.0 | 26.29 | 29.8 | 0.0 | 1.08 | 13.34 | 46.75 | 100.0 |
| gas_share_elec | 399.0 | 60.6 | 32.82 | 0.0 | 35.15 | 62.08 | 95.91 | 100.0 |
| nuclear_share_elec | 399.0 | 0.22 | 1.73 | 0.0 | 0.0 | 0.0 | 0.0 | 22.92 |
| hydro_share_elec | 357.0 | 3.74 | 6.11 | 0.0 | 0.0 | 0.31 | 5.75 | 30.77 |
| solar_share_elec | 399.0 | 1.31 | 3.72 | 0.0 | 0.0 | 0.02 | 0.35 | 29.96 |
| wind_share_elec | 399.0 | 0.92 | 2.47 | 0.0 | 0.0 | 0.0 | 0.31 | 16.72 |
| biofuel_share_elec | 399.0 | 0.07 | 0.27 | 0.0 | 0.0 | 0.0 | 0.02 | 2.57 |
| other_renewables_share_elec | 399.0 | 0.14 | 0.67 | 0.0 | 0.0 | 0.0 | 0.03 | 5.74 |
| other_renewables_share_elec_exc_biofuel | 315.0 | 0.09 | 0.47 | 0.0 | 0.0 | 0.0 | 0.0 | 3.19 |
| electricity_demand_per_capita_kwh | 399.0 | 6417.96 | 6519.05 | 78.62 | 1723.78 | 3222.99 | 9294.45 | 24176.99 |
| mix_share_sum_pct | 399.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |


## Year-on-year jumps above 50% (kept, not deleted)

| iso3 | year | electricity_generation_twh | change |
|---|---|---|---|
| LBN | 2022 | 4.37 | -0.577 |
| YEM | 2023 | 5.12 | 0.69 |


## Plots
![missing](figures/04_missing_before_after.png)
![distribution](figures/05_generation_before_after.png)
