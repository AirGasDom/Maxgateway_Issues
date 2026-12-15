# Signal / RSSI extracts — e335 bench (concentrator 1.2.1-3)

Built from `../home_root_logs/` (captured 12/14; `log.txt` refreshed 12/15 ~13:40) with `rssi_extract.py`. All times UTC.

| File | Source on gateway | Interval | Columns |
|---|---|---|---|
| `rssi_6h.csv` | `/home/root/logs/log.txt` + `archived/log.txt_*` (written by boot_job/at_reboot) | 6 h (00/06/12/18) | `utc, rssi_pct, source` — ofono strength, 0–100 |
| `signal_1min.csv` | `archived/rssi_sampler.csv_*` (12/07–12/08) and `test_signal.log` (12/10 18:02 – 12/13 03:29) | 1 min | `utc, ofono_strength, rsrq_db, rsrp_dbm, snr_db, ppp0, source` — QMI values; blank = modem returned nothing |

Coverage: 6-hour RSSI 12/03 18:00 – 12/15 12:00; 1-minute QMI 12/07 15:29 – 12/13 03:29 (logger stopped when its script was deleted).
