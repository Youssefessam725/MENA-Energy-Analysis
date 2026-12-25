# Validation report

| check | passed | failing_rows | severity |
|---|---|---|---|
| Raw files match manifest hashes | True | 0 | critical |
| Unique (iso3, year) | True | 0 | critical |
| Countries from reference list | True | 0 | critical |
| Years inside study period | True | 0 | critical |
| Complete country-year grid | True | 0 | critical |
| Shares between 0 and 100 | True | 0 | critical |
| Consumption not negative | True | 0 | critical |
| No negative energy values | True | 0 | critical |
| Share sum inside 95-105% | True | 0 | warning |
| Share sum fully verifiable (no missing components) | False | 84 | warning |
| OWID: raw = used + rejected | True | 0 | critical |
| EIA: raw = used + rejected | True | 0 | critical |
| Wikipedia: raw = used + rejected | True | 0 | critical |
| KAPSARC: raw = used + rejected | True | 0 | critical |
