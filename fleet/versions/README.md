# Gateway versions and update dates

Started 2026-12-11. One row per 00:10:EC gateway registered on the REST account (207), in `gateway_versions.csv`:
site, concentrator version, last known update date, diagnostic-app and remote-command versions (with install dates
once answered), last post to the REST server.

## Sources, in order of preference

1. **rpm install time** (`updated`, `update_detail` = "installed (rpm INSTALLTIME)"): answer to a read-only job queued
   2026-12-11 on every gateway, `rpm -q --qf '%{NAME} %{VERSION}-%{RELEASE} %{INSTALLTIME:date}\n' concentrator
   diagnostic-app remote-command`. Job IDs in `queued2.tsv`. (`queued.tsv`: an earlier plain `rpm -q` job, same day.)
   Gateways check their queue every 12 h, or on a `GetMessages` SMS.
2. **Exact dates from the issue notes** (`UPDATE_NOTES` in `../fleetlib/corrections.py`): 22:41, 21:F0, 01:E3:35.
3. **Package-job results** in the REST records (`MGWPKG1` replies, parsed into `pkg.tsv`): the 1.2.0-4
   rollout batch, records 1806630–1806648, 11/15–16.
4. **First seen** (`Version.csv`, from `Concentrator Fleet Versions (1).xlsx`): an upper bound only ("by this date").

`last_post` is the gateway's own clock on its newest RSSI/NetState record; `last_record_id` is the server's insertion
order (≈1820851 was 12/10 00:00), so it also counts job replies.

## Refresh

```sh
python3 fleet/fleet.py refresh              # re-fetches records (read-only, ~6 min, ~370 MB into rec/, git-ignored), rebuilds the tables
python3 fleet/fleet.py refresh --no-fetch   # only rebuilds, from the records already in rec/
```

12/12: rollback jobs for 21:D8, 21:E6 and 01:DB:1D deleted before they ran (records 1824550-53, 1824562-69). Only the read-only version and SIM-number jobs remain queued on them.
