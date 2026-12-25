"""Reports, data dictionary and README. Every number comes from this run."""
import pandas as pd
from .clean import MIX
from .common import P, ROOT, COUNTRIES, ISO3, START, END, TH, CHANGES, change, md_table, save_json, write_md

DESC = {
    "country_name": ("Country name (reference list)", "text"), "iso3": ("ISO 3166-1 alpha-3, join key", "code"),
    "year": ("Calendar year, join key", "year"), "period_end_date": ("31 December of the year", "ISO date"),
    "population": ("Population", "persons"), "energy_source": ("Energy source", "text"),
    "share_percent": ("Share of generation", "%"), "share_sum_status": ("Result of the 95-105% check", "label"),
    "mix_share_sum_pct": ("Sum of mutually exclusive shares", "%"), "owid_twh": ("Generation, OWID", "TWh"),
    "eia_twh": ("Generation, EIA converted to TWh", "TWh"), "abs_diff_twh": ("|OWID - EIA|", "TWh"),
    "pct_diff": ("|OWID - EIA| / mean of both x 100", "%"), "diff_over_5pct": ("pct_diff above threshold", "bool"),
    "merge_status": ("Matched / OWID only / EIA only", "label"), "any_imputed": ("Row has an interpolated value", "bool"),
    "imputed_indicators": ("Columns interpolated in this row", "text"), "tariff_value_sar": ("Published tariff, denominator unspecified", "SAR"),
    "sector": ("Tariff sector", "text"), "consumption_slab": ("Tariff slab", "kWh"), "quantity": ("capacity or energy", "label"),
    "raw_value": ("Number as written on the page", "see raw_unit"), "raw_unit": ("Unit as written", "text"),
    "value_mw": ("Capacity", "MW"), "value_twh": ("Energy", "TWh"), "year_start": ("First year parsed", "year"),
    "year_end": ("Last year parsed", "year"), "row_text": ("Source table row, footnotes removed", "text"),
    "source_url": ("Page URL", "url"), "validation_status": ("Wikipedia values are unverified candidates", "label"),
}

SOURCES = """## Our World in Data energy file (CSV download)
- Reliability: high; a documented compilation (Ember, Energy Institute) with a codebook. It is secondary, not the original publisher.
- Readability: one tidy CSV, about 130 columns.
- Cleanliness: regional aggregates mixed with countries; many missing years outside our panel.
- Longevity: maintained on GitHub and updated regularly; values can be revised, so we keep a hashed snapshot.

## US EIA international API (free key)
- Reliability: official US government statistics; independent processing, but upstream national data may be shared with OWID.
- Readability: nested JSON, offset paging, a unit on every row.
- Cleanliness: units differ by series; non-numeric placeholders are possible.
- Longevity: stable versioned API (v2).

## Wikipedia electricity-sector pages (scraped)
- Reliability: low to medium; community edited, so values stay UNVERIFIED_CANDIDATE.
- Readability: HTML tables with different layouts per country.
- Cleanliness: footnotes, MW mixed with GW, year ranges, planned projects.
- Longevity: pages change at any time; we parse only the cached snapshot.

## Extra: KAPSARC tariffs (Saudi Arabia only) and Ember (used only to trace a number)
- KAPSARC gives the only price series here; its unit denominator is not documented.
- Ember is one of the original publishers OWID cites.
"""


def dictionary():
    rows = []
    for path in sorted(P["final"].glob("*.csv")):
        if path.name == "data_dictionary.csv":
            continue
        d = pd.read_csv(path)
        for c in d.columns:
            if c in DESC:
                desc, unit = DESC[c]
            else:
                unit = "%" if c.endswith(("_share_elec", "_pct")) else "kWh/person" if c.endswith("_kwh") else "TWh" if c.endswith("_twh") else ""
                desc = c.replace("_", " ")
            rows.append({"file": path.name, "column": c, "description": desc, "unit": unit, "dtype": str(d[c].dtype),
                         "missing_pct": round(d[c].isna().mean() * 100, 2)})
    pd.DataFrame(rows).to_csv(P["final"] / "data_dictionary.csv", index=False)


def aggregate_effect(before):
    """What does keeping 'World' do to the average? Compare like with like."""
    b = before.dropna(subset=["electricity_generation_twh"])
    col = "electricity_generation_twh"
    mena = b[b["iso_code"].isin(ISO3)]
    t = pd.DataFrame({
        "mena_only": mena.groupby("year")[col].mean(),
        "mena_plus_World_row": pd.concat([mena, b[b["country"] == "World"]]).groupby("year")[col].mean(),
        "all_countries_no_aggregates": b[b["iso_code"].notna() & ~b["iso_code"].astype(str).str.startswith("OWID_")].groupby("year")[col].mean(),
        "every_raw_row": b.groupby("year")[col].mean()}).reset_index()
    t.to_csv(P["reports"] / "aggregate_filtering_impact.csv", index=False)
    return t


def run(main, before, check, matched, long, merge_info, counts, report, trace, notes):
    # change log
    change("transform", "share columns", "wide -> long (country, year, source)", len(long))
    pd.DataFrame(CHANGES).to_csv(P["reports"] / "cleaning_changelog.csv", index=False)
    dictionary()

    count_table = pd.DataFrame([{"source": k, "raw": v["raw"], "used": v["used"], "rejected": v["rejected"]} for k, v in counts.items()])
    write_md("integration_report.md", "Integration report",
             md_table(pd.DataFrame(list(merge_info.items()), columns=["item", "value"])),
             "\n## Row reconciliation per source\n", md_table(count_table),
             "\nWikipedia rows are extracted values; KAPSARC is a left join on (iso3, year).\n")

    missing = pd.read_csv(P["reports"] / "missing_before_after.csv")
    ranges = main.select_dtypes("number").describe().T.reset_index().rename(columns={"index": "column"}).round(2)
    g = main["electricity_generation_twh"].groupby(main["iso3"])
    jumps = main.assign(change=g.pct_change(fill_method=None))
    jumps = jumps.loc[jumps["change"].abs() > 0.5, ["iso3", "year", "electricity_generation_twh", "change"]].round(3)
    write_md("data_quality_report.md", "Data quality report",
             "## Row counts\n", md_table(count_table), "\n## Missingness (%)\n", md_table(missing.round(2)),
             f"\n## Duplicates\nDuplicate (iso3, year) rows in the final panel: {main.duplicated(['iso3', 'year']).sum()}.\n",
             "\n## Ranges\n", md_table(ranges),
             "\n## Year-on-year jumps above 50% (kept, not deleted)\n", md_table(jumps),
             "\n## Plots\n![missing](figures/04_missing_before_after.png)\n![distribution](figures/05_generation_before_after.png)\n")
    (P["reports"] / "source_evaluation.md").write_text("# Source evaluation\n\n" + SOURCES, encoding="utf-8")

    by_country = matched.groupby("country_name").agg(years=("year", "count"), mean_pct=("pct_diff", "mean"), max_pct=("pct_diff", "max"),
                                                     over_5=("diff_over_5pct", "sum")).sort_values("mean_pct", ascending=False).round(2).reset_index()
    flagged = matched[matched["diff_over_5pct"]].sort_values("pct_diff", ascending=False)[["country_name", "year", "owid_twh", "eia_twh", "pct_diff"]].round(2)
    write_md("source_comparison_report.md", "OWID vs EIA",
             f"Difference = |OWID - EIA| / mean of both. Matched rows: {len(matched)}; above {TH['source_diff_pct']}%: {len(flagged)}; "
             f"mean: {matched['pct_diff'].mean():.2f}%.\n", "## By country\n", md_table(by_country), "\n## Flagged rows\n", md_table(flagged))
    save_json({"matched_rows": len(matched), "rows_over_threshold": len(flagged), "mean_pct_diff": float(matched["pct_diff"].mean())},
              "source_comparison_report.json")

    effect = aggregate_effect(before).iloc[-1]
    status = check["status"].value_counts().to_dict()
    bad = check[check["status"] != "PASS"].groupby(["country_name", "status"]).size().reset_index(name="years")
    worst = "; ".join(f"{r.country_name} {r.year}: OWID {r.owid_twh} vs EIA {r.eia_twh} ({r.pct_diff}%)" for r in flagged.head(5).itertuples())
    traced = (f"{trace['country']} {trace['year']} generation: OWID {trace['owid_value_twh']} TWh, Ember "
              f"{trace['original_value_twh']} TWh, status {trace['status']}. OWID cites: {trace['owid_cited_sources']}")
    write_md("findings.md", "Findings and method notes",
             f"## Tracing one number to its source\n{traced}\n",
             f"## Regional totals\n`src/clean.py` keeps only the {len(ISO3)} ISO3 codes in config.yaml; rows without an ISO code or with "
             f"an OWID_ code are aggregates. In {int(effect.year)} the MENA mean is {effect.mena_only:.1f} TWh; adding only the World row "
             f"makes it {effect['mena_plus_World_row']:.1f} TWh.\n",
             f"## Share-sum check\n`src/transform.py`, {TH['share_min']}-{TH['share_max']}%. Status counts: {status}. Rows not fully passing:\n\n" + md_table(bad),
             "## Unit conversion\n`TO_TWH` in `src/common.py`, applied in `clean_eia()` (`e['eia_twh'] = value_raw * factor`). "
             "BKWH = billion kWh = 1 TWh. OWID is already TWh.\n",
             f"## Missing years\n`fill_short_gaps()` fills internal gaps of up to {TH['max_fill_gap_years']} years only. A straight line over a longer "
             f"period would invent data and could hide a war or outage. Values filled in this run: {int((main['imputed_indicators'] != '').sum())} rows.\n",
             f"## Where the sources disagree\n{worst or 'none above the threshold'}. Neither source is ground truth and they may share an origin. "
             "Check these country-years against the national publisher before saying which one to trust.\n",
             "## Why the area chart shows shares only\nStacked shares are parts of a fixed whole (100%). Stacked absolute energy makes "
             "only the bottom layer easy to read and suggests a part-of-whole reading that changes in the total would hide.\n")

    findings = "\n\n".join(
        f"### {n.split(chr(10))[1].split(']')[0][2:]}\n![](reports/figures/{n.split(chr(10))[0][3:]})\n\n{n.strip().split(chr(10))[-1]}"
        for n in notes[:6])
    readme = f"""# MENA Electricity, {START}-{END}

A reproducible data pipeline and Streamlit dashboard comparing electricity generation, mix, consumption and prices
across {len(ISO3)} Middle East and North Africa countries.

## Highlights
- {len(main)} country-years, plus a long energy-mix table with {len(long):,} rows.
- Two independent downloads cross-checked: {len(matched)} matched rows, mean difference {matched['pct_diff'].mean():.2f}%,
  {int(matched['diff_over_5pct'].sum())} rows above {TH['source_diff_pct']}%.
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
- Only internal gaps of up to {TH['max_fill_gap_years']} years are interpolated; missing is never turned into zero in the data.
- Dropped rows are saved with a reason in `data/rejected/`.

## Results
{findings}

## Limitations
- OWID and EIA may share upstream data, so agreement is not proof of accuracy.
- Wikipedia values are unverified and are not merged into the main dataset.
- Prices cover Saudi Arabia only, and the unit denominator is not documented.
- Some mix components are missing for some countries, so their 100% check is partial.

## More detail
See `reports/` (findings, source comparison, data quality, validation) and `data/final/data_dictionary.csv`.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
