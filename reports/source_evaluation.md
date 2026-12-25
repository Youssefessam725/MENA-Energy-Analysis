# Source evaluation

## Our World in Data energy file (CSV download)
- Reliability: high; a documented compilation (Ember, Energy Institute) with a codebook. It is secondary, not the original publisher.
- Readability: one tidy CSV, about 130 columns.
- Cleanliness: regional aggregates mixed with countries; many missing years outside our panel.
- Longevity: maintained on GitHub and updated regularly; values can be revised, so we keep a hashed snapshot.

## US EIA international API (free key)
- Reliability: official US government statistics; independent processing, but upstream national data may be shared with OWID.
- Readability: nested JSON, offset paging, a unit on every row.
- Cleanliness: units differ by series; non-numeric placeholders are possible.
- Longevity: stable versioned API (v2).

## Wikipedia electricity-sector pages (scraped)
- Reliability: low to medium; community edited, so values stay UNVERIFIED_CANDIDATE.
- Readability: HTML tables with different layouts per country.
- Cleanliness: footnotes, MW mixed with GW, year ranges, planned projects.
- Longevity: pages change at any time; we parse only the cached snapshot.

## Extra: KAPSARC tariffs (Saudi Arabia only) and Ember (used only to trace a number)
- KAPSARC gives the only price series here; its unit denominator is not documented.
- Ember is one of the original publishers OWID cites.
