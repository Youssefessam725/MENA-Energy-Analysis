"""Config, paths, logging, unit conversion and the change log."""
import json, logging, time
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
P = {k: ROOT / v for k, v in CFG["paths"].items()}
for key, path in P.items():
    (path.parent if key == "log" else path).mkdir(parents=True, exist_ok=True)

COUNTRIES = CFG["countries"]
ISO3 = list(COUNTRIES)
START, END = CFG["years"]["start"], CFG["years"]["end"]
TH = CFG["thresholds"]

# The only conversion table: value x factor = TWh
TO_TWH = {"TWH": 1.0, "BKWH": 1.0, "GWH": 1e-3, "MKWH": 1e-3, "MWH": 1e-6, "KWH": 1e-9}


def twh_factor(unit):
    """Factor to TWh; NaN for an unknown unit (never guessed)."""
    return TO_TWH.get(str(unit).strip().upper(), np.nan)


def setup_logging():
    logging.Formatter.converter = time.gmtime   # UTC timestamps
    logging.basicConfig(level=logging.INFO, format="%(asctime)sZ | %(levelname)s | %(message)s",
                        handlers=[logging.FileHandler(P["log"], encoding="utf-8"), logging.StreamHandler()],
                        force=True)


CHANGES = []


def change(step, column, rule, rows, before="", after=""):
    CHANGES.append({"step": step, "column": column, "rule": rule, "rows_affected": int(rows),
                    "example_before": before, "example_after": after})


def save_json(obj, name):
    (P["reports"] / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def md_table(df):
    cell = lambda v: "" if pd.isna(v) else str(v).replace("|", "/").replace("\n", " ")
    lines = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines) + "\n"


def write_md(name, title, *parts):
    (P["reports"] / name).write_text(f"# {title}\n\n" + "\n".join(parts), encoding="utf-8")
