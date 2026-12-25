# Visualization notes

## 01_egypt_mix_area.png
![Egypt: electricity generation shares by source](figures/01_egypt_mix_area.png)

In 2024 the largest source was gas (81.3%); in 2004 it was gas (75.8%).

## 02_per_person_lines.png
![Electricity use per person by country](figures/02_per_person_lines.png)

In 2024 Bahrain used the most per person (23,919 kWh) and Yemen the least (129 kWh).

## 03_source_difference.png
![OWID vs EIA: mean difference by country](figures/03_source_difference.png)

Saudi Arabia has the largest mean gap (3.71%); the median country is at 0.50%.

## 04_missing_before_after.png
![Missing values per column, before and after cleaning](figures/04_missing_before_after.png)

Average missingness falls from 19.6% to 1.6%, mainly because the reference-list filter removes areas with sparse data (not because values were invented).

## 05_generation_before_after.png
![Electricity generation before and after cleaning](figures/05_generation_before_after.png)

The raw maximum is 30,930 TWh (a regional or World row); the cleaned maximum is 455 TWh.

## 06_merge_status.png
![OWID-EIA merge: matched and one-source rows](figures/06_merge_status.png)

399 rows matched, 0 only in OWID, 0 only in EIA.

## 07_capacity_wiki_vs_eia.png
![Installed capacity: Wikipedia vs EIA (latest matched year)](figures/07_capacity_wiki_vs_eia.png)

2 countries have a comparable total; Wikipedia values are unverified.

## 08_saudi_tariff.png
![Saudi residential tariff, lowest slab](figures/08_saudi_tariff.png)

The tariff ranged from 0.05 to 0.18 SAR.
