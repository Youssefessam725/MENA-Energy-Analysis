"""Stage 4: share-sum check and long energy-mix table."""
import numpy as np
from .clean import MIX
from .common import P, TH


def run(main):
    check = main[["country_name", "iso3", "year", *MIX]].copy()
    check["share_sum"] = check[MIX].sum(axis=1, min_count=1)
    present = check[MIX].notna().sum(axis=1)
    inside = check["share_sum"].between(TH["share_min"], TH["share_max"])
    check["status"] = np.select(
        [present == 0, check["share_sum"] > TH["share_max"], inside & (present == len(MIX)), inside, present == len(MIX)],
        ["NO_DATA", "FAIL", "PASS", "PASS_WITH_MISSING_COMPONENTS", "FAIL"], default="INCOMPLETE_COMPONENTS")
    check.to_csv(P["reports"] / "share_sum_check.csv", index=False)
    main["mix_share_sum_pct"] = check["share_sum"]
    main["share_sum_status"] = check["status"]
    main["period_end_date"] = main["year"].astype(str) + "-12-31"
    long = main.melt(["country_name", "iso3", "year", "period_end_date", "share_sum_status"], MIX,
                     "energy_source", "share_percent").dropna(subset=["share_percent"])
    long["energy_source"] = long["energy_source"].str.replace("_share_elec", "", regex=False)
    long.sort_values(["iso3", "year", "energy_source"]).to_csv(P["final"] / "electricity_mix_long.csv", index=False)
    return check, long
