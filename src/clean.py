"""Stage 3: OWID and EIA cleaning, rejected rows, gap policy, name matching."""
import difflib, json, unicodedata
import numpy as np
import pandas as pd
from .common import P, COUNTRIES, ISO3, START, END, TH, change, twh_factor
from .ingest import cached

COLUMNS = {
    "electricity_generation_twh": "electricity_generation",
    "electricity_demand_twh": "electricity_demand",
    "fossil_electricity_twh": "fossil_electricity",
    "renewables_electricity_twh": "renewables_electricity",
    "low_carbon_electricity_twh": "low_carbon_electricity",
    "electricity_generation_per_capita_kwh": "per_capita_electricity",
    "population": "population",
    **{f"{s}_share_elec": f"{s}_share_elec" for s in
       ["fossil", "renewables", "low_carbon", "coal", "oil", "gas", "nuclear", "hydro", "solar", "wind", "biofuel",
        "other_renewables"]},
    "other_renewables_share_elec_exc_biofuel": "other_renewables_share_elec_exc_biofuel",
}
# mutually exclusive parts only, so nothing is counted twice
MIX = [f"{s}_share_elec" for s in ["coal", "oil", "gas", "nuclear", "hydro", "solar", "wind", "biofuel"]] + \
      ["other_renewables_share_elec_exc_biofuel"]


def fill_short_gaps(values, max_gap=TH["max_fill_gap_years"]):
    """Linear fill of INTERNAL gaps of at most max_gap years. Returns (values, filled_mask)."""
    v = np.asarray(values, dtype=float).copy()
    filled = np.zeros(len(v), dtype=bool)
    known = np.flatnonzero(~np.isnan(v))
    for a, b in zip(known[:-1], known[1:]):
        if 0 < b - a - 1 <= max_gap:
            v[a + 1:b] = np.linspace(v[a], v[b], b - a + 1)[1:-1]
            filled[a + 1:b] = True
    return v, filled


def clean_owid():
    raw = pd.read_csv(cached("owid_energy.csv"), low_memory=False)
    keep = {new: old for new, old in COLUMNS.items() if old in raw.columns}

    # every raw row is either used or rejected with a reason
    reason = np.select(
        [~raw["year"].between(START, END),
         raw["iso_code"].isna() | raw["iso_code"].astype(str).str.startswith("OWID_"),
         ~raw["iso_code"].isin(ISO3),
         raw.duplicated(["iso_code", "year"])],
        ["outside study period", "regional or income aggregate", "country not in reference list", "duplicate country-year"],
        default="")
    rejected = raw.loc[reason != "", ["country", "iso_code", "year", "electricity_generation", "electricity_demand"]]
    rejected.assign(reject_reason=reason[reason != ""]).to_csv(P["rejected"] / "owid_rejected.csv", index=False)
    for r, n in pd.Series(reason[reason != ""]).value_counts().items():
        ex = raw.loc[reason == r, "country"].iloc[0]
        change("filter", "row", f"reject: {r}", n, f"{ex}", "moved to data/rejected/owid_rejected.csv")

    used = raw[reason == ""].rename(columns={old: new for new, old in keep.items()}).rename(columns={"iso_code": "iso3"})
    grid = pd.MultiIndex.from_product([ISO3, range(START, END + 1)], names=["iso3", "year"]).to_frame(index=False)
    main = grid.merge(used[["iso3", "year", *keep]], on=["iso3", "year"], how="left", validate="one_to_one")
    main.insert(0, "country_name", main["iso3"].map(COUNTRIES))
    main["electricity_demand_per_capita_kwh"] = main["electricity_demand_twh"] * 1e9 / main["population"].where(main["population"] > 0)
    change("derive", "electricity_demand_per_capita_kwh", "demand_twh * 1e9 / population", main["electricity_demand_per_capita_kwh"].notna().sum())

    # invalid values -> missing (never zero)
    invalid = []
    for c in [c for c in main.columns[3:]]:
        bad = (main[c] < 0) | ((main[c] > 100) if c.endswith("_share_elec") else False)
        for r in main.loc[bad, ["iso3", "year", c]].itertuples(index=False):
            invalid.append({"iso3": r[0], "year": r[1], "column": c, "original_value": r[2], "reject_reason": "negative or share outside 0-100"})
        change("invalid values", c, "negative / share>100 -> missing", bad.sum())
        main.loc[bad, c] = np.nan
    pd.DataFrame(invalid, columns=["iso3", "year", "column", "original_value", "reject_reason"]).to_csv(P["rejected"] / "invalid_values.csv", index=False)

    # short gaps only, never for shares or population
    main["imputed_indicators"] = ""
    gaps = []
    for c in [c for c in main.columns if c.endswith(("_twh", "_kwh"))]:
        total, example = 0, ""
        for iso, g in main.groupby("iso3"):
            values, filled = fill_short_gaps(g[c])
            idx = g.index[filled]
            if len(idx):
                main.loc[g.index, c] = values
                main.loc[idx, "imputed_indicators"] += c + ";"
                total += len(idx)
                example = f"{iso} {int(main.loc[idx[0], 'year'])}"
            left = g.loc[np.isnan(values), "year"]
            if len(left):
                gaps.append({"iso3": iso, "column": c, "years_left_missing": ";".join(map(str, left))})
        change("gap fill", c, f"linear, internal gaps <= {TH['max_fill_gap_years']} years", total, example and f"{example}: empty", example and "interpolated")
    pd.DataFrame(gaps, columns=["iso3", "column", "years_left_missing"]).to_csv(P["reports"] / "gaps_left_missing.csv", index=False)
    main["any_imputed"] = main["imputed_indicators"] != ""
    main.to_csv(P["interim"] / "owid_clean.csv", index=False)

    before = raw[raw["year"].between(START, END)].rename(columns={old: new for new, old in keep.items()})
    counts = {"raw": len(raw), "used": int((reason == "").sum()), "rejected": int((reason != "").sum())}
    return main, before, counts


def clean_eia():
    pages = json.loads(cached("eia_generation_pages.json").read_text(encoding="utf-8"))
    raw = pd.json_normalize([r for p in pages for r in p["data"]])
    units = raw["unit"].astype(str).value_counts().rename_axis("unit_seen").reset_index(name="rows")
    units["factor_to_twh"] = units["unit_seen"].map(twh_factor)
    units.to_csv(P["reports"] / "eia_units_seen.csv", index=False)

    e = raw.assign(iso3=raw["countryRegionId"], year=pd.to_numeric(raw["period"], errors="coerce"),
                   value_raw=pd.to_numeric(raw["value"], errors="coerce"), factor=raw["unit"].map(twh_factor))
    e["eia_twh"] = e["value_raw"] * e["factor"]            # <- unit conversion applied here
    reason = np.select(
        [~e["iso3"].isin(ISO3), ~e["year"].between(START, END), e["value_raw"].isna(), e["factor"].isna(),
         e["value_raw"] < 0, e.duplicated(["iso3", "year"])],
        ["country not in reference list", "outside study period", "non-numeric value", "unknown unit",
         "negative value", "duplicate country-year"], default="")
    raw.assign(reject_reason=reason)[reason != ""].to_csv(P["rejected"] / "eia_rejected.csv", index=False)
    good = e[reason == ""].astype({"year": int})[["iso3", "year", "value_raw", "unit", "factor", "eia_twh"]]
    change("unit conversion", "eia value", "value * TO_TWH[unit]", len(good),
           f"{good.iloc[0].value_raw} {good.iloc[0].unit}", f"{good.iloc[0].eia_twh} TWh")
    for r, n in pd.Series(reason[reason != ""]).value_counts().items():
        change("filter", "eia row", f"reject: {r}", n)
    good.to_csv(P["interim"] / "eia_clean.csv", index=False)
    match_names(raw)
    return good, {"raw": len(raw), "used": len(good), "rejected": len(raw) - len(good)}


def normalize_name(name):
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return " ".join(text.lower().split())


def match_names(raw):
    """Exact match first, then fuzzy. Threshold 0.76 accepts Turkiye->Turkey but not Iran<->Iraq (0.75)."""
    ref = {normalize_name(n): n for n in COUNTRIES.values()}
    rows = []
    for name in sorted(raw["countryRegionName"].dropna().unique()):
        key = normalize_name(name)
        hit = [key] if key in ref else difflib.get_close_matches(key, ref, n=1, cutoff=TH["fuzzy_name"])
        method = "exact" if key in ref else ("fuzzy" if hit else "unmatched")
        score = round(difflib.SequenceMatcher(None, key, hit[0]).ratio(), 3) if hit else None
        rows.append({"eia_name": name, "matched_to": ref[hit[0]] if hit else "", "method": method, "score": score})
        if method == "fuzzy":
            change("name matching", "country_name", f"fuzzy >= {TH['fuzzy_name']}", 1, name, ref[hit[0]])
    pd.DataFrame(rows).to_csv(P["reports"] / "name_matching.csv", index=False)
