"""Stage 1: download once into data/raw (dated, never overwritten) and keep MANIFEST.csv.
Without download=True nothing touches the network."""
import hashlib, json, logging, os, time, urllib.robotparser
from datetime import datetime, timezone
import pandas as pd
import requests
from .common import CFG, P, ISO3, COUNTRIES, START, END

MANIFEST = P["raw"] / "MANIFEST.csv"
HTTP = CFG["http"]


def cached(name):
    """Latest dated snapshot of `name`, or None."""
    hits = sorted(P["raw"].glob(f"????-??-??_{name}"))
    return hits[-1] if hits else None


def save_raw(name, data, url, rows=None, notes=""):
    now = datetime.now(timezone.utc)
    path = P["raw"] / f"{now:%Y-%m-%d}_{name}"
    with open(path, "xb") as fh:          # "x": refuses to overwrite a raw file
        fh.write(data)
    entry = pd.DataFrame([{"file": path.name, "source_url": url, "retrieved_at_utc": now.isoformat(timespec="seconds"),
                           "sha256": hashlib.sha256(data).hexdigest(), "rows": rows, "notes": notes}])
    entry.to_csv(MANIFEST, mode="a", header=not MANIFEST.exists(), index=False)
    logging.info("raw saved: %s", path.name)
    return path


def verify_manifest():
    """Return the list of raw files that are missing or whose hash changed."""
    if not MANIFEST.exists():
        return ["MANIFEST.csv missing"]
    bad = []
    for r in pd.read_csv(MANIFEST).itertuples():
        path = P["raw"] / r.file
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != r.sha256:
            bad.append(r.file)
    return bad


def user_agent():
    # read from the environment so a personal address never lands in the repository
    email = os.environ.get("CONTACT_EMAIL", "").strip()
    if not email:
        raise SystemExit("Set the CONTACT_EMAIL environment variable before downloading.")
    return {"User-Agent": f"mena-electricity/1.0 (contact: {email})"}


def get(url, **kwargs):
    last = None
    for attempt in range(HTTP["retries"]):
        try:
            r = requests.get(url, headers=user_agent(), timeout=HTTP["timeout"], **kwargs)
            if r.status_code == 429 or r.status_code >= 500:
                raise RuntimeError(f"HTTP {r.status_code}")
            r.raise_for_status()
            return r
        except Exception as exc:
            last = str(exc).replace(os.environ.get("EIA_API_KEY") or "\0", "***")
            logging.warning("attempt %s failed for %s: %s", attempt + 1, url, last)
            if "404" in last:
                break
            time.sleep(2 ** attempt)
    raise RuntimeError(f"download failed: {url}: {last}")


def fetch_file(name, url, notes, optional=False):
    if cached(name):
        return
    try:
        save_raw(name, get(url).content, url, notes=notes)
    except RuntimeError as exc:
        if not optional:
            raise
        logging.warning("optional source skipped: %s", exc)


def fetch_eia(kind):
    name = f"eia_{kind}_pages.json"
    if cached(name):
        return
    key = (os.environ.get("EIA_API_KEY") or "").strip()
    if not key:
        raise SystemExit("Set the EIA_API_KEY environment variable before --download.")
    cfg = CFG["eia"]
    pages, offset, total = [], 0, None
    while total is None or offset < total:
        params = [("api_key", key), ("frequency", "annual"), ("data[0]", "value"), ("start", START), ("end", END),
                  ("sort[0][column]", "period"), ("sort[0][direction]", "asc"),
                  ("sort[1][column]", "countryRegionId"), ("sort[1][direction]", "asc"),
                  ("offset", offset), ("length", cfg["page_length"])]
        params += [(f"facets[{k}][]", v) for k, v in cfg[kind].items()]
        params += [("facets[countryRegionId][]", c) for c in ISO3]
        resp = get(cfg["url"], params=params).json()["response"]   # the key is not in "response"
        page = resp.get("data", [])
        total = int(resp.get("total", len(page)))
        if not page:
            break
        pages.append(resp)
        offset += len(page)
        logging.info("EIA %s: %s/%s rows, units=%s", kind, offset, total, sorted({str(r.get("unit")) for r in page}))
        time.sleep(HTTP["delay_seconds"])
    save_raw(name, json.dumps(pages).encode(), cfg["url"], rows=offset, notes=f"offset paging, {cfg[kind]}")


def wiki_slug(country):
    return "wiki_" + country.lower().replace(" ", "_") + ".html"


def wiki_url(country):
    the = "the_" if country == "United Arab Emirates" else ""
    return f"https://en.wikipedia.org/wiki/Electricity_sector_in_{the}{country.replace(' ', '_')}"


def fetch_wikipedia():
    robots = urllib.robotparser.RobotFileParser()
    robots.parse(get("https://en.wikipedia.org/robots.txt").text.splitlines())
    for country in COUNTRIES.values():
        name, url = wiki_slug(country), wiki_url(country)
        if cached(name):
            continue
        if not robots.can_fetch(user_agent()["User-Agent"], url):
            logging.warning("robots.txt disallows %s", url)
            continue
        fetch_file(name, url, "Wikipedia HTML snapshot", optional=True)
        time.sleep(HTTP["delay_seconds"])


def fetch_kapsarc():
    if cached("kapsarc_tariffs.json"):
        return
    rows, offset, total, url = [], 0, None, CFG["kapsarc"]["url"]
    try:
        while total is None or offset < total:
            payload = get(url, params={"limit": 100, "offset": offset}).json()
            page, total = payload.get("results", []), payload.get("total_count", 0)
            if not page:
                break
            rows += page
            offset += len(page)
            time.sleep(HTTP["delay_seconds"])
        save_raw("kapsarc_tariffs.json", json.dumps(rows).encode(), url, rows=len(rows))
    except RuntimeError as exc:
        logging.warning("optional source skipped: %s", exc)


def run(download):
    if download:
        user_agent()
        fetch_file("owid_energy.csv", CFG["owid"]["data"], "OWID energy dataset")
        fetch_file("owid_codebook.csv", CFG["owid"]["codebook"], "OWID codebook")
        fetch_eia("generation")
        fetch_eia("capacity")
        fetch_wikipedia()
        fetch_kapsarc()
        fetch_file("ember_yearly.csv", CFG["ember"]["url"], "Ember, for the discovery trace", optional=True)
    missing = [n for n in ["owid_energy.csv", "owid_codebook.csv", "eia_generation_pages.json"] if not cached(n)]
    if missing:
        raise SystemExit(f"Raw files missing {missing}. Run once: python -m src.pipeline --download")
    bad = verify_manifest()
    if bad:
        raise SystemExit(f"Raw files do not match MANIFEST hashes: {bad}")


if __name__ == "__main__":
    # Quick check of the API connection: 10 EIA records, printed only, nothing saved.
    cfg = CFG["eia"]
    params = [("api_key", os.environ["EIA_API_KEY"]), ("frequency", "annual"), ("data[0]", "value"), ("offset", 0), ("length", 10)]
    params += [(f"facets[{k}][]", v) for k, v in cfg["generation"].items()]
    params += [("facets[countryRegionId][]", c) for c in ISO3]
    print(pd.DataFrame(get(cfg["url"], params=params).json()["response"]["data"]).to_string())
