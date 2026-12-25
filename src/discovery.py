"""Discovery: trace one OWID number back to the publisher it was compiled from."""
import logging
import pandas as pd
from .common import CFG, P, save_json
from .ingest import cached


def run():
    t = CFG["ember"]["trace"]
    book = pd.read_csv(cached("owid_codebook.csv"))
    meta = book[book["column"] == "electricity_generation"].iloc[0]
    owid = pd.read_csv(cached("owid_energy.csv"), usecols=["iso_code", "year", "electricity_generation"])
    value = owid.loc[(owid["iso_code"] == t["iso3"]) & (owid["year"] == t["year"]), "electricity_generation"]
    result = {**t, "owid_value_twh": float(value.iloc[0]) if len(value) else None, "owid_unit": meta["unit"],
              "owid_cited_sources": meta["source"], "original_value_twh": None, "status": "MANUAL_CHECK_REQUIRED"}
    path = cached("ember_yearly.csv")
    if path:
        try:
            e = pd.read_csv(path, low_memory=False)
            col = {c.strip().lower(): c for c in e.columns}
            area = next(col[c] for c in ["area", "country or region", "country"] if c in col)
            year = col["year"]
            src = next(col[c] for c in ["electricity source", "variable"] if c in col)
            val = next(col[c] for c in ["generation (twh)", "value"] if c in col)
            m = e[(e[area] == t["country"]) & (e[year] == t["year"]) & (e[src].str.lower() == "total generation")]
            if "unit" in col:
                m = m[m[col["unit"]] == "TWh"]
            original = float(m[val].iloc[0])
            gap = abs(original - result["owid_value_twh"]) / original * 100
            result.update(original_value_twh=original, pct_difference=round(gap, 3),
                          status="CONFIRMED" if gap < 0.5 else "DIFFERS (release dates may differ)")
        except (StopIteration, KeyError, IndexError, TypeError, ValueError) as exc:
            logging.warning("Ember file layout not recognised (%s); check the value by hand", exc)
    save_json(result, "discovery_trace.json")
    return result
