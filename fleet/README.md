# Fleet: concentrators, sites and motes

Everything runs through one command, from the repo folder:

```sh
python3 fleet/fleet.py                                     # menu
python3 fleet/fleet.py acs                                 # download/update ACS sites: opens ACS, files the export in web_data/
python3 fleet/fleet.py gateways [TEXT] [--motes]           # phone, version, last update, last mote reading per gateway
python3 fleet/fleet.py status                              # which sites are down (newest web_data/Dashboard_*.csv)
python3 fleet/fleet.py import "<workbook>.xlsx"            # fleet workbook -> the three tables below
python3 fleet/fleet.py refresh                             # REST records -> versions/, then the site table (~6 min)
python3 fleet/fleet.py sites                               # only rebuild concentrator_site_motes.csv
python3 fleet/fleet.py annotate EXPORT.csv                 # add concentrator/version columns to an ACS export
python3 fleet/fleet.py workbook versions     WB.xlsx       # update the fleet workbook (needs openpyxl)
python3 fleet/fleet.py workbook missed       WB.xlsx MISSED.csv
python3 fleet/fleet.py workbook last-reading WB.xlsx MOTES_STATUS.csv
python3 fleet/fleet.py workbook add-missing  WB.xlsx MOTES_STATUS.csv
```

`--help` works on every command. `annotate` and `workbook` edit the given file in place; re-running replaces, not duplicates.

**Version corrections** entered by hand all go in `fleetlib/corrections.py`. After editing it, run `fleet.py sites`.

## Tables

Built 2026-12-10 from `Concentrator Fleet Versions (1).xlsx` (Version sheet as of 2026-12-08; conc-motes sheet).

- `fleet_gateways_sites.csv`: one row per gateway (330): concentrator version, activity, last REST date, main site, mote count, other companies.
- `fleet_motes.csv`: one row per mote (971): its gateway, company, address, and the gateway's version and activity.
- `concentrator_site_motes.csv`: one row per concentrator with site(s), current version (corrections, else REST, else the
  workbook), phone, last post and its mote list. `status` reads this one.
- `versions/`: per-gateway version, last update date and last REST post, from the REST records (see `versions/README.md`).

## Command notes

- `acs`: the ACS login has a reCAPTCHA, so you log in and export the full dashboard as CSV yourself; the command waits for
  it in the downloads folder (`--downloads DIR`), checks it, lists new/gone sites and motes, and copies it to `web_data/`.
  `acs FILE.csv` files an export you already have. An export with under half the usual motes is refused (`--force`).
- `gateways`: TEXT is a site, gateway or mote MAC, or phone (parts work). `--silent 24`: only gateways with no mote reading
  for 24 h. `--csv OUT.csv`: also save, with the source of each value; one row per mote with `--motes`.
  - Mote -> gateway is from the fleet workbook, since ACS exports don't name the gateway. Unmatched ACS motes are listed last.
  - Phone: SIM answer or `corrections.PHONES`, else the Telit export (`web_data/telit_max_gateway.csv`) by MAC, else by the
    ICCID on the serial-number list.
  - Version = concentrator package; `by DATE` = seen on that version by then, not an install date. `app_version` (CSV only)
    marked "as shipped" is from the serial-number list and is often out of date.
  - Last mote reading: newest per mote over every `Dashboard_*` and `motes_status_*` export in `web_data/`.
- `annotate`: appends Concentrator, ConcentratorVersion, VersionUpdated and VersionNote, keyed by mote MAC
  (`CellPhoneNumber`, or the column given). 12/14 missed readings: 9 of 80 rows, 5 of 31 sites, have a known version;
  the rest are off the REST account, non-00:10:EC, or silent on REST for months.
- `workbook versions`: conc-motes columns Concentrator version / Version updated / Version note.
- `workbook missed`: conc-motes column "Last reading (missed)" and a missed-readings sheet (export rows + version columns).
- `workbook last-reading`: conc-motes column last_reading_date (or the existing "Last Readings" column): latest
  CurrentDate per mote.
- `workbook add-missing`: appends export motes not on conc-motes (gateway blank, the export doesn't name it; the note
  names the customer's only gateway when there is one), shaded yellow, and formats row 1 as a frozen, filtered header.
  Stops if column H holds something other than last readings. 12/15: 27 motes added (Valero Benicia ×10, Zeta Energy ×4, …).

## Code

`fleet.py` is the command line and menu; `fleetlib/` has `acs.py`, `gateways.py`, `phones.py`, `tables.py` (import, sites), `rest.py` (refresh), `versions.py` (version
lookup, annotate), `workbook.py`, `status.py`, `corrections.py` and `common.py`. `versions/rollback_1.1.7-r19.sh` and
`versions/sim_number.sh` are not part of it: they run on the gateway, as REST jobs.
