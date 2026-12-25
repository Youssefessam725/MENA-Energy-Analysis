"""Six required figures (pandas plotting), two extras, and one finding each."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator
from .clean import MIX
from .common import P, CFG, COUNTRIES, ISO3, write_md
from .ingest import cached

NOTES = []


def save(ax, name, title, xlabel, ylabel, finding):
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if xlabel == "Year":
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.figure.tight_layout()
    ax.figure.savefig(P["figures"] / name, dpi=150, bbox_inches="tight")
    plt.close(ax.figure)
    NOTES.append(f"## {name}\n![{title}](figures/{name})\n\n{finding}\n")


def run(main, before, merged, matched, tariff, wiki):
    NOTES.clear()
    egy = main[(main["iso3"] == "EGY") & main["share_sum_status"].str.startswith("PASS")].set_index("year")[MIX].fillna(0)
    egy.columns = [c.replace("_share_elec", "") for c in egy.columns]
    ax = egy.plot.area(figsize=(11, 5.5))
    ax.set_ylim(0, 100)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    last = egy.iloc[-1]
    save(ax, "01_egypt_mix_area.png", "Egypt: electricity generation shares by source", "Year", "Share of generation (%)",
         f"In {egy.index[-1]} the largest source was {last.idxmax()} ({last.max():.1f}%); in {egy.index[0]} it was "
         f"{egy.iloc[0].idxmax()} ({egy.iloc[0].max():.1f}%).")

    wide = main.pivot(index="year", columns="country_name", values="electricity_demand_per_capita_kwh")
    styles = ["-" if i < 10 else "--" for i in range(wide.shape[1])]
    ax = wide.plot(figsize=(12, 6.5), color=list(plt.get_cmap("tab20").colors[:wide.shape[1]]), style=styles)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)
    end = wide.iloc[-1].dropna()
    save(ax, "02_per_person_lines.png", "Electricity use per person by country", "Year", "kWh per person",
         f"In {wide.index[-1]} {end.idxmax()} used the most per person ({end.max():,.0f} kWh) and {end.idxmin()} the least ({end.min():,.0f} kWh).")

    diff = matched.groupby("country_name")["pct_diff"].mean().sort_values()
    ax = diff.plot.barh(figsize=(10, 6))
    save(ax, "03_source_difference.png", "OWID vs EIA: mean difference by country", "Mean difference (%)", "Country",
         f"{diff.index[-1]} has the largest mean gap ({diff.iloc[-1]:.2f}%); the median country is at {diff.median():.2f}%.")

    cols = [c for c in main.columns if c in before.columns and c not in ("iso3", "year")]
    missing = pd.DataFrame({"raw OWID rows (all areas)": before[cols].isna().mean() * 100,
                            "cleaned MENA panel": main[cols].isna().mean() * 100}).sort_values("raw OWID rows (all areas)")
    missing.to_csv(P["reports"] / "missing_before_after.csv", index_label="column")
    ax = missing.plot.barh(figsize=(11, 9))
    save(ax, "04_missing_before_after.png", "Missing values per column, before and after cleaning", "Missing (%)", "Column",
         f"Average missingness falls from {missing.iloc[:, 0].mean():.1f}% to {missing.iloc[:, 1].mean():.1f}%, mainly because "
         "the reference-list filter removes areas with sparse data (not because values were invented).")

    col = "electricity_generation_twh"
    a, b = before[col][before[col] > 0], main[col][main[col] > 0]
    bins = np.logspace(np.log10(min(a.min(), b.min())), np.log10(a.max()), 40)
    values = pd.concat([a.reset_index(drop=True).rename("before: all areas incl. regions"),
                        b.reset_index(drop=True).rename("after: MENA countries")], axis=1)
    ax = values.plot.hist(bins=bins, alpha=0.55, figsize=(10, 6))
    ax.set_xscale("log")
    save(ax, "05_generation_before_after.png", "Electricity generation before and after cleaning", "TWh (log scale)", "Country-years",
         f"The raw maximum is {a.max():,.0f} TWh (a regional or World row); the cleaned maximum is {b.max():,.0f} TWh.")

    count = merged["merge_status"].value_counts().reindex(["Matched", "OWID only", "EIA only"], fill_value=0)
    ax = count.plot.bar(figsize=(8, 5), rot=0)
    ax.bar_label(ax.containers[0])
    save(ax, "06_merge_status.png", "OWID-EIA merge: matched and one-source rows", "Merge result", "Country-year rows",
         f"{count['Matched']} rows matched, {count['OWID only']} only in OWID, {count['EIA only']} only in EIA.")

    path = cached("eia_capacity_pages.json")
    if path and len(wiki):
        e = pd.DataFrame([r for p in json.loads(path.read_text()) for r in p["data"]])
        # EIA capacity unit "MK" = million kilowatts = GW
        e["eia_gw"] = pd.to_numeric(e["value"], errors="coerce") * e["unit"].map({"MK": 1.0, "MKW": 1.0, "GW": 1.0, "MW": 0.001})
        total = wiki[(wiki["quantity"] == "capacity") & wiki["row_text"].str.contains(r"^(?:total )?installed (?:electricity )?capacity", case=False, regex=True)]
        total = total.assign(iso3=total["country_name"].map({v: k for k, v in COUNTRIES.items()}), year=total["year_start"].astype(int),
                             wiki_gw=total["value_mw"] / 1000).drop_duplicates(["iso3", "year"])
        both = total.merge(e.assign(iso3=e["countryRegionId"], year=e["period"].astype(int))[["iso3", "year", "eia_gw"]], on=["iso3", "year"])
        if len(both):
            latest = both.sort_values("year").groupby("country_name").tail(1).set_index("country_name")[["wiki_gw", "eia_gw"]]
            latest.to_csv(P["reports"] / "capacity_wiki_vs_eia.csv")
            ax = latest.plot.bar(figsize=(10, 5))
            save(ax, "07_capacity_wiki_vs_eia.png", "Installed capacity: Wikipedia vs EIA (latest matched year)", "Country", "GW",
                 f"{len(latest)} countries have a comparable total; Wikipedia values are unverified.")
    if len(tariff):
        ax = tariff.plot(x="year", y="tariff_value_sar", drawstyle="steps-post", marker="o", legend=False, figsize=(10, 4.5))
        save(ax, "08_saudi_tariff.png", "Saudi residential tariff, lowest slab", "Year", "SAR (denominator unspecified)",
             f"The tariff ranged from {tariff['tariff_value_sar'].min()} to {tariff['tariff_value_sar'].max()} SAR.")
    write_md("visualization_notes.md", "Visualization notes", *NOTES)
    return list(NOTES)
