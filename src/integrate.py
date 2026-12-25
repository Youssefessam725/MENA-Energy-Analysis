"""Stage 5: OWID <-> EIA on (iso3, year), prices, country-year summary."""
import json
import numpy as np
import pandas as pd
from .common import CFG, P, COUNTRIES, START, END, TH
from .ingest import cached


def compare(main, eia):
    owid = main[["iso3", "year", "electricity_generation_twh"]].dropna().rename(columns={"electricity_generation_twh": "owid_twh"})
    m = owid.merge(eia[["iso3", "year", "eia_twh"]], on=["iso3", "year"], how="outer", indicator=True, validate="one_to_one")
    m.insert(0, "country_name", m["iso3"].map(COUNTRIES))
    m["merge_status"] = m.pop("_merge").map({"both": "Matched", "left_only": "OWID only", "right_only": "EIA only"}).astype(str)
    m["abs_diff_twh"] = (m["owid_twh"] - m["eia_twh"]).abs()
    m["pct_diff"] = m["abs_diff_twh"] / ((m["owid_twh"] + m["eia_twh"]) / 2).replace(0, np.nan) * 100
    m["diff_over_5pct"] = m["pct_diff"] > TH["source_diff_pct"]
    m.to_csv(P["final"] / "owid_eia_full_merge.csv", index=False)
    matched = m[m["merge_status"] == "Matched"]
    matched.to_csv(P["final"] / "owid_eia_source_comparison.csv", index=False)
    return m, matched, {"keys": "iso3 + year", "cardinality": "one-to-one", "owid_rows_before": len(owid),
                        "eia_rows_before": len(eia), "rows_after_outer_merge": len(m),
                        **m["merge_status"].value_counts().to_dict()}


def prices():
    cols = ["country_name", "iso3", "year", "sector", "consumption_slab", "tariff_value_sar"]
    path = cached("kapsarc_tariffs.json")
    counts = {"raw": 0, "used": 0, "rejected": 0}
    out = pd.DataFrame(columns=cols)
    if path:
        k = pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))
        k.columns = k.columns.str.lower()
        year = pd.to_numeric(k["year"].astype(str).str[:4], errors="coerce")
        value = pd.to_numeric(k["value"], errors="coerce")
        reason = np.select(
            [~k["sector"].astype(str).str.strip().str.casefold().eq("residential"),
             k["consumption_slabs"].astype(str).str.strip() != CFG["kapsarc"]["slab"],
             ~year.between(START, END), value.isna()],
            ["not residential sector", "other consumption slab", "outside study period", "non-numeric value"], default="")
        reason = pd.Series(reason, index=k.index)
        dup = k.assign(y=year)[reason == ""].duplicated("y")
        reason.loc[dup[dup].index] = "duplicate year"
        k.assign(reject_reason=reason)[reason != ""].to_csv(P["rejected"] / "kapsarc_rejected.csv", index=False)
        good = reason == ""
        out = pd.DataFrame({"year": year[good].astype(int), "tariff_value_sar": value[good]}).sort_values("year")
        out = out.assign(country_name="Saudi Arabia", iso3="SAU", sector="Residential", consumption_slab=CFG["kapsarc"]["slab"])[cols]
        counts = {"raw": len(k), "used": len(out), "rejected": int((~good).sum())}
    out.to_csv(P["final"] / "residential_electricity_prices.csv", index=False)
    return out, counts


def summary(main, merged, tariff):
    cols = ["country_name", "iso3", "year", "period_end_date", "electricity_generation_twh", "electricity_demand_twh",
            "electricity_demand_per_capita_kwh", "electricity_generation_per_capita_kwh", "fossil_electricity_twh",
            "renewables_electricity_twh", "low_carbon_electricity_twh", "fossil_share_elec", "renewables_share_elec",
            "mix_share_sum_pct", "share_sum_status", "any_imputed", "imputed_indicators"]
    out = main[cols].merge(merged[["iso3", "year", "eia_twh", "pct_diff", "diff_over_5pct"]], on=["iso3", "year"], how="left", validate="one_to_one")
    if len(tariff):
        out = out.merge(tariff[["iso3", "year", "tariff_value_sar"]], on=["iso3", "year"], how="left", validate="one_to_one")
    else:
        out["tariff_value_sar"] = np.nan
    out.to_csv(P["final"] / "country_year_summary.csv", index=False)
    main.to_csv(P["final"] / "mena_electricity_dataset.csv", index=False)
    return out
