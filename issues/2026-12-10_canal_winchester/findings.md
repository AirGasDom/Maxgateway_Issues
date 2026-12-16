# OHIOHEALTH CANAL WINCHESTER: CellConcentrator 0010ec022234

**Status:** open. **Both motes silent since 2026-11-20 ~01:00 EST. The gateway is still powered and holding a cellular data session (Telit, 12/10 16:55 EST), but it has posted nothing to REST since 11/30 00:00 EST and moves only ~150 KB/day.**
**Opened:** 2026-12-10 · **Last updated:** 2026-12-12

## Symptom

Both sensors at the site stopped reporting at the same time, 2026-11-20 00:59/01:00, three days after the gateway was upgraded to concentrator 1.2.0-4. Still silent in the mote plots exported 2026-12-10 04:49.

## Site and unit

| Item | Value | Source |
|---|---|---|
| Site | OHIOHEALTH CANAL WINCHESTER, 625 West Waterloo St, Canal Winchester, OH 43110 (region Great Lakes, branch N471) | `../../fleet/fleet_gateways_sites.csv`, dashboard |
| Gateway | `00:10:EC:02:22:34`, `CellConcentrator-0010ec022234` | fleet table |
| Software | concentrator **1.2.0-4** (upgraded from **1.1.8-r0** by mgwctl package job, REST record 1806642, about 11/16), diagnostic-app 1.1.0-r14 (unchanged), app V 1.01.08 | REST `_write` channel |
| `/var/log` | `-> /misc/log` since Jun 2025 (record 1806442) | REST |
| SIM phone number (MSISDN) | **5448292971, confirmed**: Telit SIM ICCID 89014104273788603556, IMEI 350195684721990, Custom 1 "OH Health Canal", Custom 3 "MAC: 00:10:EC:02:22:34", Custom 4 "SN: 139828", AT&T, rate plan Optimus 30304 Data | Telit page |
| Motes (2) | `00:17:0D:00:00:75:9C:7B` Left OX USP300; `00:17:0D:00:00:75:9E:00` Right OX USP300 (cylinder pressure, psig) | fleet table, dashboard |
| Site contact on dashboard | Erin Black | dashboard |

## Mote plots (`Plot_00170D0000759C7B_…csv`, `Plot_00170D0000759E00_…csv`, exported 2026-12-10 04:49)

Both cover 11/12 00:04 → 11/20 01:00, one reading every 5 min, 2,315 and 2,316 readings.

- **Both stop on the same 5-minute cycle**: Left 11/20 00:59:56 (2488 psig), Right 01:00:15 (892 psig). Nothing after, through the 12/10 export. A shared stop points at the gateway/manager side, not the sensors.
- **No dropouts before that.** One 10-min gap on Left (11/18 19:39 → 19:49); otherwise every 5-min reading is present on both.
- **The 11/17 reboot after the upgrade is visible but lost no data**: reading timestamps shift phase at 02:34 (from :45/:46 s to :39/:40 s), right after the gateway's `Powered_on` record at 02:31:04 EST. So the plot times are Eastern, and the motes rejoined at once on 1.2.0-4.
- **11/12 ~09:30–10:45: both sensors briefly read ~0, one after the other** (Left 09:39–09:49, Right 10:14–10:39), then returned to their previous pressures. Looks like a service visit (sensors or regulators disconnected and refitted), not a cylinder change.
- **Right cylinder is the one in use**: 1883 → 892 psig over 8 days, ~125 psig/day and faster after 11/17. At that rate it would have run out around 11/26–11/27, unseen. Left (reserve) stays at ~2480–2560 with daily temperature swing.

## Cellular signal history (`rssi_0010ec022234.csv`, chart: `rssi_canal_winchester_chart.html`)

Source: the gateway's REST `_write` channel (`{"RSSI": n}` records), read 2026-12-10 with `mgwctl records --channel write`. 20,281 readings, 2025-03-30 → 2026-11-30. Conversion as for E Dubuque: CSQ ≈ strength × 31 / 100, dBm = −113 + 2 × CSQ.

| Period | Interval | Signal |
|---|---|---|
| 2025-03 → 2025-04 | 15 min | 100 (−51 dBm, CSQ 31) |
| 2025-08 → 2026-02-04 | 15 min | Almost all 80 (−63 dBm); 1 zero |
| 2026-02-04 → 2026-05-14 | — | No readings for 99 days |
| 2026-05-14 → 2026-11-30 | 6 h | 80 or 100 (−63 / −51 dBm); 1 zero (Sept) |
| **2026-11-20 (motes stop) → 11-30** | 6 h | **100 or 80, unchanged** |

- **Only 2 zeros in 20,281 readings; lowest non-zero 60 (−75 dBm).** Cellular signal is not the problem at this site, unlike E Dubuque's 21:F0.
- **The gateway kept posting RSSI for 10 days after the motes went silent**, so it was powered and had a cellular data path.
- **Last record of any kind: 1815776, 11/30 00:00:01 EST.** Nothing since (read 12/10).
- The 11/24 06:00 → 11/30 records (IDs 1815693–1815776, consecutive in steps of ~3) were posted as one backlog after 11/30, so the REST link was not posting live from about 11/24.

## Telit SIM (`Telit Cinterion Cloud - 89014104273788603556.mhtml`, saved 2026-12-10 ~17:16 EST)

- **Status Activated, session Active, LTE (EUTRAN) on AT&T.** Network location fix near 5145 Carbondale Dr, Columbus (cell-based, ~10 km from the site).
- **One unbroken data session (`6B4D4E04465FF168`) since 12/05 10:55:44 EST**, last update 12/10 16:55:44 EST, IP 10.104.212.134.
- **That session has moved only 789 KB in 5¼ days** (238 KB up, 551 KB down): ~150 KB/day, 4–6 KB per hourly RADIUS update. For comparison, E Dubuque 22:5B (working) used ~4 MB/day.
- Month to date 5.69 MB, so about 4.9 MB went over 12/01 → 12/05, before this session began (likely another reboot or reconnect at 12/05 10:55, but there is no REST record of it).
- Page totals for its selected range: 658 data records, 68.6 MB cumulative, 2.14 MB/day average. Only the first page of 20 records was saved, and per-day volumes are not in the saved page.
- **So the gateway is alive and on cellular now, but neither the concentrator (ACS mote data) nor the REST scripts (RSSI every 6 h) are getting anything through.** The trickle looks like keepalives or the hourly network check, not application traffic.

## Boots and uptime (REST `_write`)

| When (EST) | Record | Note |
|---|---|---|
| 11/15 00:01 | uptime | up 29 days, load average ~1.1–1.2 (on 1.1.8-r0) |
| ~11/16 | 1806642 | Package job: concentrator 1.1.8-r0 → 1.2.0-4 |
| 11/17 02:31 | Powered_on | Reboot after upgrade; motes carried on (see plots) |
| **11/20 ~01:00** | — | **Both motes stop** |
| 11/20 13:34 | Powered_on | Reboot 12.5 h later (cause unknown: site power cycle or watchdog); motes did not come back |
| 11/22 00:01 | uptime | up 1 day 9:57, **load average 0.12–0.21** |
| 11/24 09:25 | Powered_on | Reboot |
| 11/25 08:35 | Powered_on | Reboot |
| 11/29 00:01 | uptime | up 3 days 14:50, load average 0.32–0.46 |
| 11/30 00:00 | RSSI 80 | Last record |

The load average fell from ~1.1–1.3 (every weekly uptime record before the upgrade) to 0.1–0.5 after the motes stopped. That may just be 1.2.0-4 using less CPU, or it may mean the concentrator/Dust process is no longer running. No uptime record exists between the upgrade and 11/20 to tell these apart.

## Open questions / next steps

- The gateway is reachable over cellular now: text `GetMessages` to 544-829-2971 to make it poll the REST queue, and queue read-only jobs (process list, Dust manager mote list, logs around 11/20 01:00 EST). `getCellInfo` should text back the signal.
- Save the Telit Usage tab with more rows (or export it) to get per-day volume for 11/09 → 12/10, to see when the traffic dropped.
- When it is reachable: Dust manager mote list, whether the concentrator process is running, and its log around 11/20 01:00 EST.
- Same pattern as E Dubuque 22:41 (gateway online, motes silent)? 22:41 was on 1.2.1-3; this unit is on 1.2.0-4.
- Ask the site whether anything happened at ~01:00 on 11/20 or 13:34 that day, and whether the Right cylinder ran out.

## 12/11: rolled back to concentrator 1.1.7-r19 (fleet rollback)

Part of the 12/11 fleet rollback of every 1.2.0-4 gateway (`../../fleet/versions/rollback_1.1.7-r19.sh`, job IDs in
`../../fleet/versions/queued_rollback.tsv`). 22:34 took the jobs at its scheduled check on 12/11 (~17:00–18:00 UTC):

- Result record **1824591**: before concentrator 1.2.0-4 → **`Downgraded … Complete!`**, now **1.1.7-r19**,
  `/service/concentrator: up … 10 seconds`, **app V 1.01.07**. Full log on the gateway: `/home/root/rollback_1179.log`.
- RSSI_FIX and remote-command were then removed (scheduled 120 s after). 22:34 takes no more REST jobs.
- SIM query (record 1824597): SubscriberNumbers **15448292971**, matching Telit.
- Still no RSSI/NetState posts: newest is 11/30 00:00 EST (checked 12/12 12:11 UTC). Since 12/11 00:00 no gateway in
  the fleet has posted RSSI, so this no longer singles out 22:34.

**Open:** whether the two motes (00:17:0D:00:00:75:9C:7B, 00:17:0D:00:00:75:9E:00) came back after the restart on
1.1.7-r19. Needs a BAM/Dashboard plot export after 12/11 18:00 UTC.

## 12/12: Telit after the rollback (`../Telit Cinterion Cloud - 89014104273788603556.mhtml`, saved 12/12 12:21 UTC)

- Last synced 12/12 05:30 EST; Data Session **Active**; month-to-date 11.29 MB (5.69 MB on 12/10).
- 12/11 16:02 UTC: old session ended (`User Request`) and a new one started (IP 10.103.79.78), still open at 12/12 12:02 UTC.
- Hourly volume, KB: 12/11 09:40–15:45 UTC **0.1–26 per hour** (the ~150 KB/day of the outage) → 16:02–17:02 **52** →
  17:02–18:02 **231** (the rollback's dnf download) → from 18:02 **389–398 every hour**, steady to 12/12 01:02 (last row
  saved). The RADIUS session counter agrees: 2,622 KB at 18:02 → 9,758 KB at 12/12 12:02 (~395 KB/h).
- That is **~9.5 MB/day**, 60× the outage rate and over twice working 22:5B (~4 MB/day). So since the restart on
  1.1.7-r19 the app is sending something steadily. It may be the two motes reporting again (plus any backlog), or
  repeated failing POSTs: 1.1.7-r19 has no MTU fix and ppp0 was mtu 1500 on 12/10 (see the socket-errors issue).
  The mote plots after 12/11 18:00 UTC will tell which.

**12/12, ACS dashboard (user):** still no readings since 11/20. So the ~395 KB/h since the restart on 1.1.7-r19 is not
mote data reaching ACS. The likeliest reading is the socket-errors pattern (`../2026-10-19_socket-errors`): app
V 1.01.07 on ppp0 mtu 1500 → `Sock Recv ERROR` → `Too many failed sockets` → app reset, over and over, with few or no
readings pushed. Unconfirmed: remote-command is gone, so this needs the serial console or a site visit
(`ip link show ppp0`, `grep -c "Sock Recv ERROR" /var/log/concentrator.log`, motes joined in the CLI `MoteList`).
