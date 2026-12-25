"""Stage 6: validation checks."""
import pandas as pd
from .common import P, ISO3, START, END, md_table, write_md
from .ingest import verify_manifest


def run(main, check, counts):
    shares = main[[c for c in main.columns if c.endswith("_share_elec")]]
    energy = main[[c for c in main.columns if c.endswith(("_twh", "_kwh"))]]
    results = [
        ("Raw files match manifest hashes", len(verify_manifest()), "critical"),
        ("Unique (iso3, year)", main.duplicated(["iso3", "year"]).sum(), "critical"),
        ("Countries from reference list", (~main["iso3"].isin(ISO3)).sum(), "critical"),
        ("Years inside study period", (~main["year"].between(START, END)).sum(), "critical"),
        ("Complete country-year grid", abs(len(main) - len(ISO3) * (END - START + 1)), "critical"),
        ("Shares between 0 and 100", int(((shares < 0) | (shares > 100)).sum().sum()), "critical"),
        ("Consumption not negative", (main["electricity_demand_twh"] < 0).sum(), "critical"),
        ("No negative energy values", int((energy < 0).sum().sum()), "critical"),
        ("Share sum inside 95-105%", (check["status"] == "FAIL").sum(), "warning"),
        ("Share sum fully verifiable (no missing components)", (check["status"] != "PASS").sum(), "warning"),
    ] + [(f"{s}: raw = used + rejected", abs(c["raw"] - c["used"] - c["rejected"]), "critical") for s, c in counts.items()]
    report = pd.DataFrame(results, columns=["check", "failing_rows", "severity"])
    report.insert(1, "passed", report["failing_rows"] == 0)
    report.to_csv(P["reports"] / "validation_report.csv", index=False)
    write_md("validation_report.md", "Validation report", md_table(report))
    return report
