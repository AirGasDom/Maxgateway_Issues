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

`concentrator_site_motes.py` → `concentrator_site_motes.csv`: one row per concentrator with site(s), current version
(REST where known, else the workbook), phone, last post and its mote list.

`add_versions.py <acs_export.csv>`: appends Concentrator, ConcentratorVersion, VersionUpdated and VersionNote to an ACS
export keyed by mote MAC (`CellPhoneNumber`), in place. Used on `../missed_readings.csv` (12/14: 9 of 80 rows, 5 of 31
sites, have a known version; the rest are off the REST account, non-00:10:EC, or silent on REST for months).

Workbook (needs openpyxl, run without `-I`; both edit the .xlsx in place and re-running replaces, not duplicates):
- `conc_motes_versions.py <workbook.xlsx>`: conc-motes columns Concentrator version / Version updated / Version note,
  from `add_versions.version()` (REST, 12/11 rollback results and status, test-unit override; else the Version sheet).
- `missed_to_workbook.py <workbook.xlsx> <missed_readings.csv>`: conc-motes column "Last reading (missed)" and a
  missed-readings sheet (export rows + concentrator/version columns).
- `last_reading_to_workbook.py <workbook.xlsx> <motes_status.csv>`: conc-motes column last_reading_date (or the
  existing "Last Readings" column): latest CurrentDate per mote from an ACS mote-status export.
- `missing_motes_to_workbook.py <workbook.xlsx> <motes_status.csv>`: appends export motes not on conc-motes (gateway
  blank, the export doesn't name it; the note names the customer's only gateway when there is one), shaded yellow, and
  formats row 1 as a frozen, filtered header. 12/15: 27 motes added (Valero Benicia ×10, Zeta Energy ×4, …).
