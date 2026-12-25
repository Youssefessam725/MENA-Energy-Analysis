"""Scraping and text features, from the cached HTML only: footnotes, MW/GW, year ranges."""
import io, logging, re
import numpy as np
import pandas as pd
from bs4 import BeautifulSoup
from .common import P, COUNTRIES, END, change, twh_factor
from .ingest import cached, wiki_slug, wiki_url

FOOTNOTE = re.compile(r"\[[^\]]{1,25}\]")
NUM = r"(?<![\d.,])(\d[\d,]*(?:\.\d+)?)"
CAPACITY = re.compile(NUM + r"\s*(MW|GW)\b", re.I)
ENERGY = re.compile(NUM + r"\s*(TWh|GWh|MWh|kWh)\b", re.I)
YEAR_RANGE = re.compile(r"\b((?:19|20)\d{2})\s*[–—-]\s*((?:19|20)\d{2}|\d{2})\b")
YEAR = re.compile(r"\b((?:19|20)\d{2})\b")
TO_MW = {"MW": 1.0, "GW": 1000.0}


def clean_text(x):
    return " ".join(FOOTNOTE.sub("", str(x)).replace("\xa0", " ").split())


def parse_years(text):
    m = YEAR_RANGE.search(text)
    if m:
        first, tail = int(m[1]), m[2]
        last = int(tail) if len(tail) == 4 else int(str(first)[:2] + tail)
        if first <= last:
            return first, last
    m = YEAR.search(text)
    return (int(m[1]), int(m[1])) if m else (None, None)


def _row(country, value, unit, years_text, text):
    unit = unit.upper()
    value = float(value.replace(",", ""))
    capacity = unit in TO_MW
    first, last = parse_years(years_text)
    return {"country_name": country, "source_url": wiki_url(country), "quantity": "capacity" if capacity else "energy",
            "raw_value": value, "raw_unit": unit, "value_mw": value * TO_MW[unit] if capacity else np.nan,
            "value_twh": np.nan if capacity else value * twh_factor(unit), "year_start": first, "year_end": last,
            "row_text": text}


def run():
    found, pages, missing, footnotes = [], 0, [], 0
    for country in COUNTRIES.values():
        path = cached(wiki_slug(country))
        if not path:
            missing.append({"country": country, "url": wiki_url(country), "reason": "no cached page"})
            continue
        pages += 1
        html = path.read_text(encoding="utf-8", errors="replace")
        footnotes += len(BeautifulSoup(html, "lxml").select("sup.reference"))
        try:
            tables = pd.read_html(io.StringIO(html))
        except ValueError:
            tables = []
        for t in tables:
            cols = [clean_text(" ".join(str(p) for p in (c if isinstance(c, tuple) else [c]) if "Unnamed" not in str(p))) for c in t.columns]
            for values in t.itertuples(index=False):
                cells = [clean_text(v) if pd.notna(v) else "" for v in values]
                text = " | ".join(c for c in cells if c)
                without_units = ENERGY.sub(" ", CAPACITY.sub(" ", text))
                for regex in (CAPACITY, ENERGY):
                    found += [_row(country, v, u, without_units, text) for v, u in regex.findall(text)]
                for i, col in enumerate(cols):           # unit written in the header: "Capacity (MW)"
                    unit = re.search(r"\b(MW|GW|TWh|GWh|MWh)\b", col, re.I)
                    if unit and re.fullmatch(r"\d[\d,]*(\.\d+)?", cells[i]):
                        others = " ".join(c for j, c in enumerate(cells) if j != i) + " " + col
                        found.append(_row(country, cells[i], unit[1], others, text))
    columns = ["country_name", "source_url", "quantity", "raw_value", "raw_unit", "value_mw", "value_twh", "year_start", "year_end", "row_text"]
    d = pd.DataFrame(found, columns=columns)
    reason = np.select(
        [d.duplicated(["country_name", "raw_value", "raw_unit", "row_text"]), d["raw_value"] <= 0,
         d["year_start"].isna(), d["year_start"].astype(float) > END],
        ["duplicate extraction", "non-positive value", "no year found", "future or planned year"], default="")
    d.assign(reject_reason=reason)[reason != ""].to_csv(P["rejected"] / "wikipedia_rejected.csv", index=False)
    good = d[reason == ""].assign(validation_status="UNVERIFIED_CANDIDATE").astype({"year_start": "Int64", "year_end": "Int64"})
    good.to_csv(P["final"] / "wikipedia_candidates.csv", index=False)
    pd.DataFrame(missing, columns=["country", "url", "reason"]).to_csv(P["reports"] / "wiki_missing_pages.csv", index=False)
    change("text cleaning", "wikipedia cells", "remove [n] footnote markers", footnotes, "3,200 MW[12]", "3,200 MW")
    change("unit conversion", "value_mw", "GW * 1000 -> MW", (good["raw_unit"] == "GW").sum(), "1.5 GW", "1500 MW")
    for r, n in pd.Series(reason[reason != ""]).value_counts().items():
        change("filter", "wikipedia value", f"reject: {r}", n)
    logging.info("wikipedia: %s pages, %s values kept", pages, len(good))
    return good, {"raw": len(d), "used": len(good), "rejected": int((reason != "").sum()), "pages": pages}
