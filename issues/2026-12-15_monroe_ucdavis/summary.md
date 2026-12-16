# Monroe Energy (22:33) and UC Davis MidTown (21:E6): summary and action items

2026-12-15 (Monroe updated 12/15 afternoon: shipped version; still no REST registration). Sources: Telit page `web_data/Monroe_Eng_22-33-89014104273788621988.mhtml` (first page of each table only;
daily usage decoded from its chart, checked against the 12/04 tooltip), `web_data/Dashboard_12-15-2026 11-43-07.csv`,
`web_data/motes_status_12-15-2026.csv`, `web_data/telit_max_gateway.csv`, REST records via mgwctl.

## Monroe Energy LLC, Trainer PA: 00:10:EC:02:22:33

| | |
|---|---|
| SIM | ICCID 89014104273788621988, MSISDN 5772193966, AT&T, activated, session active |
| REST | **Not registered**: inserting a command for `CellConcentrator-0010ec022233_read` returns HTTP 403; no records ever |
| Version | **Shipped with v1.01.07** (concentrator 1.1.7), build 02-A030-001, per the Build Revision Serial Number List. Current version unconfirmed: not in the 12/08 Version sheet, no REST result |
| Motes | 12; **all 12 in Missed Readings** |

**What happened**
- 11 motes stopped together, between **10:47 and 11:12 PM EST on 12/13**.
- Right OX (75:9D:AC) stopped earlier, at 12:47 AM on 12/09; treat this as a separate mote fault.
- Cellular is fine:
  - Data use was a steady 6.7–9.9 MB/day from 11/14 to 12/13, with no change when the readings stopped.
  - ~400 KB/h through 12/15 12:40 PM EST.
  - The 12/14 total (2.6 MB) is low only because the portal last synced at 8:08 AM EST that day.
- **10:15 PM EST session reset on 12/13 and 12/14**: the session was torn down and reopened. On 12/13 an 803 KB burst and
  three 5-minute reconnects followed, and the motes went silent 30–60 minutes later. Only two nights are visible on the
  saved page, so it's not yet known whether this happens every night.
- Conclusion: the gateway is powered and online, but its readings aren't reaching the server. Two possible causes,
  not yet distinguished:
  1. the concentrator's posts are failing (Sock Recv ERROR / MTU pattern, `issues/2026-10-19_socket-errors`). It shipped
     with 1.1.7, which uses the default 1500 MTU, so this is plausible if it was never upgraded;
  2. the gateway lost its link to the mote (Dust) network, which would show as a flashing green LED.
- OhioHealth 22:34 shows the same pattern: its motes went silent on 11/20 while its SIM kept using 6–8 MB/day.

**Action items**
1. [ ] Check the current dashboard: did Monroe readings return after the 12/14 10:40 PM reconnect?
2. [ ] Ask the site for the gateway's LED color and pattern (flashing green = no Dust/sensor connection; flashing blue =
       no modem).
3. [ ] Telit portal → Usage → **Export** the full session and RADIUS history (11/14 onward). Confirm whether the 10:15 PM
       reset happens nightly, and what the traffic looked like just before 12/13.
4. [ ] Before anyone power-cycles the gateway: pull the logs with the USB log extractor (`MGW_Log_Extractor` on the
       USB321FD drive). `/var/log` is held in RAM and is lost on reboot. The snapshot also records the concentrator version.
5. [ ] Ask the REST service owner (cheshirecatsoftware.com) to register `CellConcentrator-0010ec022233_read` and
       `_write`. After that: queue a read-only version query and text **GetMessages** to 5772193966.
6. [ ] Right OX 75:9D:AC (silent since 12/09): check that mote separately (battery/radio) once the gateway is back.
7. [ ] If the site power-cycles the gateway, record the time, and confirm readings resume on the dashboard.

## UC Davis Health System – MidTown, Sacramento CA: 00:10:EC:02:21:E6

| | |
|---|---|
| SIM | ICCID 89014104273788623182, MSISDN **5883002266** (from `telit_max_gateway.csv`) |
| REST | Registered, but **not collecting commands**: 7 jobs queued and uncollected, the oldest from record 1812778 |
| Version | **1.2.0-4** (app V 1.01.08), diagnostic-app 1.1.0-r14, remote-command 1.0.4-b1, rssi_fix not installed: last REST result, record 1810254 |
| 12/11 rollback | The rollback job to 1.1.7-r19 was **deleted on 12/12 before it ran**, so it should still be on 1.2.0-4 |
| Motes | 4; **all reporting**: last readings 12/15 11:38–11:39 AM; Right CD and Right OX in High alarm, the other two NoAlarm |

**What happened**
- Readings are fine; this site is not a missed-readings site.
- The problem is the remote command channel: the gateway has not taken any queued REST job since about record 1812778.
  As a result, none of these have answered:
  - the 12/10–12/11 version queries,
  - the SIM-number job,
  - the 12/15 version query (`cae38cb0`).
- The version is therefore unconfirmed since record 1810254.
- It is still on 1.2.0-4, one of the builds the 12/11 fleet rollback was meant to move off.

**Action items**
1. [ ] Text **GetMessages** to 5883002266, then check `mgwctl status cae38cb0a1434156ba34bcaaf68fc153`. If it answers, all
       7 queued jobs run; they are read-only.
2. [ ] If there's still no result after the text: the gateway isn't acting on GetMessages either. Check its SMS
       handler/remote-command on site, or by serial console (USB log extractor), on the next visit.
3. [ ] Decide whether 21:E6 should still roll back to 1.1.7-r19. Its readings are healthy on 1.2.0-4, and the rollback
       job was deliberately deleted on 12/12. If yes, re-queue it only once the gateway is collecting jobs again.
4. [ ] Optional cleanup: the stale queued jobs (records 1812778, 1823470, 1823677, 1823974-76, 1827351) can be deleted
       once one version result is in hand.
