# Integration report

| item | value |
|---|---|
| keys | iso3 + year |
| cardinality | one-to-one |
| owid_rows_before | 399 |
| eia_rows_before | 399 |
| rows_after_outer_merge | 399 |
| Matched | 399 |


## Row reconciliation per source

| source | raw | used | rejected |
|---|---|---|---|
| OWID | 23377 | 399 | 22978 |
| EIA | 399 | 399 | 0 |
| Wikipedia | 505 | 363 | 142 |
| KAPSARC | 2750 | 20 | 2730 |


Wikipedia rows are extracted values; KAPSARC is a left join on (iso3, year).
