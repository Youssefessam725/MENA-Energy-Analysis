# Schedule and retry plan
Sources change monthly at most, so run on the 1st of each month at 03:00 UTC.

Linux/macOS (crontab -e, server clock in UTC):

    0 3 1 * * cd /path/to/mena-electricity && EIA_API_KEY=... CONTACT_EMAIL=... python -m src.pipeline --download >> logs/cron.log 2>&1

Windows Task Scheduler (set EIA_API_KEY and CONTACT_EMAIL as user environment variables first; time is local, so adjust to UTC):

    schtasks /create /tn MENAEnergy /sc monthly /d 1 /st 03:00 /tr "cmd /c cd /d C:\path\mena-electricity && python -m src.pipeline --download"

`--download` only fetches files that have no snapshot yet. For a refresh, run it in a fresh copy of the project
(or archive data/raw with its MANIFEST first), so old raw files are never edited.

Retry plan: each request has 3 attempts with 1 s and 2 s back-off (429 and 5xx included). If a required source
still fails, the run stops with exit code 1; rerun later and only the missing files are fetched. Optional sources
(KAPSARC, Ember, a missing Wikipedia page) are skipped and logged in logs/pipeline.log.
