# Fleet: concentrators, sites and motes

Built 2026-12-10 from `Concentrator Fleet Versions (1).xlsx` (Version sheet as of 2026-12-08; conc-motes sheet).

- `fleet_gateways_sites.csv`: one row per gateway (330): concentrator version, activity, last REST date, main site, mote count, other companies.
- `fleet_motes.csv`: one row per mote (971): its gateway, company, address, and the gateway's version and activity.

Version corrections after 12/08 (e335 → 1.2.1-3, 22:41 → 1.2.0-4, 21:F0 → 1.1.7-r19) are in `OVR` in `fleet_join.py`.

Rebuild:

```sh
python3 -I xlsx2csv.py "<workbook>.xlsx" <dir>     # writes Summary.csv, Version.csv, conc-motes.csv
python3 -I fleet_join.py <dir> .
```

`versions/`: per-gateway version, last update date and last REST post, refreshed from the REST records (see `versions/README.md`).
