"""One command runs everything:  python -m src.pipeline  [--download]"""
import argparse, logging
from . import clean, discovery, ingest, integrate, publish, scrape, transform, validate, visualize
from .common import setup_logging


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--download", action="store_true", help="fetch raw files that are not cached yet")
    download = args.parse_args().download
    setup_logging()
    logging.info("pipeline start (download=%s)", download)
    ingest.run(download)
    trace = discovery.run()
    panel, before, owid_counts = clean.clean_owid()
    eia, eia_counts = clean.clean_eia()
    wiki, wiki_counts = scrape.run()
    check, long = transform.run(panel)
    merged, matched, merge_info = integrate.compare(panel, eia)
    tariff, tariff_counts = integrate.prices()
    integrate.summary(panel, merged, tariff)
    counts = {"OWID": owid_counts, "EIA": eia_counts, "Wikipedia": wiki_counts, "KAPSARC": tariff_counts}
    report = validate.run(panel, check, counts)
    notes = visualize.run(panel, before, merged, matched, tariff, wiki)
    publish.run(panel, before, check, matched, long, merge_info, counts, report, trace, notes)
    failed = report[~report["passed"] & (report["severity"] == "critical")]
    if len(failed):
        logging.error("critical checks failed: %s", list(failed["check"]))
        raise SystemExit(1)
    logging.info("pipeline done: %s rows x %s columns", *panel.shape)


if __name__ == "__main__":
    main()
