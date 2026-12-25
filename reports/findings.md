# Findings and method notes

## Tracing one number to its source
Egypt 2022 generation: OWID 216.72 TWh, Ember 217.65 TWh, status CONFIRMED. OWID cites: Ember - Yearly Electricity Data Europe (2026) [https://ember-energy.org/data/yearly-electricity-data/]; Ember - Yearly Electricity Data (2026) [https://ember-energy.org/data/yearly-electricity-data/]; Energy Institute - Statistical Review of World Energy (2025) [https://www.energyinst.org/statistical-review/]

## Regional totals
`src/clean.py` keeps only the 19 ISO3 codes in config.yaml; rows without an ISO code or with an OWID_ code are aggregates. In 2024 the MENA mean is 122.4 TWh; adding only the World row makes it 1662.8 TWh.

## Share-sum check
`src/transform.py`, 95-105%. Status counts: {'PASS': 315, 'PASS_WITH_MISSING_COMPONENTS': 84}. Rows not fully passing:

| country_name | status | years |
|---|---|---|
| Egypt | PASS_WITH_MISSING_COMPONENTS | 21 |
| Iran | PASS_WITH_MISSING_COMPONENTS | 21 |
| Saudi Arabia | PASS_WITH_MISSING_COMPONENTS | 21 |
| United Arab Emirates | PASS_WITH_MISSING_COMPONENTS | 21 |

## Unit conversion
`TO_TWH` in `src/common.py`, applied in `clean_eia()` (`e['eia_twh'] = value_raw * factor`). BKWH = billion kWh = 1 TWh. OWID is already TWh.

## Missing years
`fill_short_gaps()` fills internal gaps of up to 2 years only. A straight line over a longer period would invent data and could hide a war or outage. Values filled in this run: 0 rows.

## Where the sources disagree
Syria 2024: OWID 24.88 vs EIA 16.18 (42.36%); Libya 2024: OWID 34.59 vs EIA 47.79 (32.04%); Syria 2023: OWID 25.02 vs EIA 18.26 (31.24%); Libya 2023: OWID 33.75 vs EIA 43.36 (24.93%); Jordan 2024: OWID 23.67 vs EIA 26.44 (11.05%). Neither source is ground truth and they may share an origin. Check these country-years against the national publisher before saying which one to trust.

## Why the area chart shows shares only
Stacked shares are parts of a fixed whole (100%). Stacked absolute energy makes only the bottom layer easy to read and suggests a part-of-whole reading that changes in the total would hide.
