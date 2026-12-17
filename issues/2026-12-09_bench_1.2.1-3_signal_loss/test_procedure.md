# Bench test: concentrator 1.2.1-3 through a total cellular signal loss

**Started:** 2026-12-09 · **Unit:** bench gateway `CellConcentrator-0010ec01e335` (e335), SIM 533-744-9804, registered with `mgwctl` · **ACS:** BAM prod-test (bamprodtest.airgas-rd.com)

## Purpose

Check how a gateway on concentrator **1.2.1-3** (the build 22:41 ran when it hung at E Dubuque on 12/06) behaves when it loses all cellular signal overnight
and then gets it back:
- Does it stay up, or hang the way 22:41 did?
- Do the base-image watchdogs (`modem_watchdog.sh` every 5 min, `ping_watchdog.sh` at 03:30) cause resets or reboots?
- When signal returns, does it re-register, bring up ppp0 with MTU 1420, and resume mote reporting on its own?

Background: `../2026-11-18_missed_reading_dubuque/findings.txt` (12/02 upgrade of 22:41, 12/06 hang, 12/08 e335 antenna test and watchdog findings).

## Access: mgwctl

Run from `~/work/maxgateway/apps/mgw-unified`. Every command below uses the same prefix:

```sh
M="python3 mgwctl.py --insecure -g CellConcentrator-0010ec01e335"
```

Each command only **queues** a job and prints `QUEUED <job id>`. To run it now, text `GetMessages` to **533-744-9804**
(otherwise it waits for the gateway's hourly poll). Then collect the reply:

```sh
python3 mgwctl.py --insecure status <job id> --wait 180
```

- `$M shell '<bash>'` for one-liners; `$M script <file.sh>` for longer scripts (scripts in `scripts/` beside this file).
- Keep replies under ~600 bytes, or they are cut off; write long output to a file under `/home/root/logs/` and print only a summary.
- `mgwctl` reaches the gateway over cellular. **From step 7 to step 11 it can't reach e335 at all**: the flash logger (step 6b) records that period,
  and step 12 reads it back. (The serial console, `tools/gw.py` on `/dev/ttyUSB1`, is an optional live view during the outage; it is not needed.)

## Procedure

| # | Step | Done via | mgwctl command | Pass criteria |
|---|---|---|---|---|
| 0 | Record start state | mgwctl | `$M shell 'hostname; uptime; rpm -q concentrator RSSI_FIX remote-command; ls -l /var/log \| cut -c40-; ip link show ppp0 \| grep -o "mtu [0-9]*"'` | Recorded below |
| 1 | Install 1.2.1-3 | mgwctl | `$M shell 'dnf -y --disablerepo=oe-packages-vpn-dev,oe-package-local-dev install concentrator-1.2.1-3 2>&1 \| grep -E "Upgraded\|Downgraded\|Installed\|Nothing to do\|Complete\|Error"; rpm -q concentrator; svc -t /service/concentrator'` (use `reinstall` if already on 1.2.1-3). 1.2.1-3 does **not** restart the app on install; the old app takes ~90 s to stop | `rpm -q concentrator` = 1.2.1-3; `mtu 1420`; `svstat` up |
| 2 | Connect one or more motes | Bench | — (power motes near the gateway) | — |
| 3 | Provision on BAM prod-test | BAM | — (add the gateway and motes in BAM prod-test) | Gateway and motes listed |
| 4 | Ensure motes are connected | mgwctl + BAM | `$M script scripts/motelist.sh` (connect line, then `MoteList`; see note 3) | Each mote state 1 (joined); readings in BAM |
| 5 | Note RSSI (baseline) | mgwctl | `$M script scripts/signal.sh` (oFono Strength, QMI RSSI/RSRQ/RSRP/SNR, ppp0, app state, last POST) | RSRP / RSRQ / SNR recorded below |
| 6 | Monitor mote signal for 2 h | mgwctl | `$M script scripts/signal.sh` at intervals; POST results: `$M shell 'grep -o "HTTP/1.0 [0-9]* [A-Za-z]*" /var/log/concentrator.log \| sort \| uniq -c'` | No resets; all mote readings reach BAM |
| 6b | Start flash logger (before step 7) | mgwctl | `$M script scripts/start_logger.sh`: every minute appends oFono/QMI signal, ppp0 state, `svstat`, and new `concentrator.log` / `syslog` lines to `/home/root/logs/test_*.log` (flash); restarts itself after a reboot (`@reboot` cron) | Reply shows logger running; first lines written |
| 7 | Remove cellular signal | Bench | — (disconnect the cellular antenna; place the gateway in an antistatic bag) | — |
| 8 | Verify no cellular signal | Flash log (read in step 12) | **Not reachable by mgwctl.** Confirmed afterwards from the flash log (step 12); optional live check on serial | Log shows oFono searching, no ppp0, RSRP ≈ −135 dBm or none, modem resets every 5 min |
| 9 | Verify motes not reporting | BAM | — (no new readings in BAM prod-test) | No readings in BAM after the signal loss |
| 10 | Leave overnight | — | — (logger keeps running; expect `ping_watchdog.sh` to reboot e335 at 03:30) | From the log: whether the app hung, restarted or rebooted, and when |
| 11 | Restore signal | Bench | — (remove the bag; reconnect the antenna) | — |
| 12 | Verify recovery and read the night's log | mgwctl + BAM | Text `GetMessages` until e335 answers; then `$M shell 'uptime; ip link show ppp0 \| grep -o "mtu [0-9]*"; svstat /service/concentrator; grep -o "HTTP/1.0 [0-9]* [A-Za-z]*" /var/log/concentrator.log \| tail -1'` and `$M script scripts/log_summary.sh`; fetch the full log with `$M get /home/root/logs/<file>` | Recovers with no manual reboot; ppp0 mtu 1420; POSTs 200 OK; motes in BAM; record minutes from restore to first BAM reading |

## Notes

1. **Logs in RAM.** e335's `/var/log -> volatile/log` (tmpfs). The 03:30 reboot wipes `concentrator.log` and `syslog`, so step 6b copies them to flash.
2. **Uploads.** RSSI records go to REST only once a day (00:02), so use the flash logger and job replies during the test, not REST records.
3. **CLI pipe.** The app's first message on `/tmp/ConcCLI_IN` only opens `/tmp/ConcCLI_OUT`; the command in it is dropped. Send a connect line first.
   The app doesn't ignore SIGPIPE. Since 12/09 a background reader on e335 copies `/tmp/ConcCLI_OUT` to `/home/root/logs/cli_out.log`, so an app write
   can't kill it. It doesn't survive a reboot: re-run `scripts/motelist.sh` after one.
4. **oFono Strength is pinned near 100 on Cat-M1.** Use QMI RSRP/RSRQ/SNR for the real signal.
5. **Watchdogs** (base image `/etc/crontab`): `modem_watchdog.sh` */5 power-cycles the modem when there is no ppp; `ping_watchdog.sh` 03:30 reboots
   when 5 pings to 8.8.8.8 fail; `check_uptime.sh` 02:30 reboots after 30 days of uptime.
6. **App restart clears the mote list.** A mote's firmware version shows in `MoteList` only after it sends a powerup since the app last started.

## Results

| # | Time (UTC) | Observation |
|---|---|---|
| 0 | 12/09 (job 4845d425) | Packages: concentrator 1.2.1-3, RSSI_FIX 1.0.3-b0, remote-command 1.0.4-b1. Up 0:13 at gateway clock 17:01 (rebooted shortly before; cause not known). ppp0 mtu 1420. **`/var/log -> volatile/log` (tmpfs, RAM): note 1 applies.** |
| 1 | 12/09 18:34 gateway clock (job 5a525cd2) | Was already on 1.2.1-3; **reinstalled** (`Reinstalled … Complete!`), app restarted (pid 3906), ppp0 mtu 1420, last POST `HTTP/1.0 200 OK`. Log `/home/root/logs/update_1213_1209_1834.log` |
| 4 | 12/10 12:32 (file `motelist_1210_1232.txt`; read by job f07a22a8) | 3 motes, all state 1 (joined): `00:17:0D:00:00:31:61:96` 1.04.00 p201, `…31:62:74` 1.04.00 p201, `…68:49:22` 3.01.03 p204. The motelist job itself (6e1b6957) ran but never posted a result. e335 has no `pgrep`/`pkill` (`killall`, `timeout`, `setsid` present). |
| 5 | 12/10 18:02–18:03 (flash logger) | Baseline: oFono blank (`getOfonoRSSI.bash` returns nothing) · RSRP −77 dBm · RSRQ −11 dB · SNR 13.2–15.8 dB. ppp0 mtu 1420. App up, pid 318, 75,497 s: started ~12/09 21:04, just after a reboot e335 reported at 12/09 21:02 (`Powered_on` record 1820560; cause not known) |
| 6 | 12/09 21:04 → 12/10 16:35 (BAM plots `Plot_00170D0000316196_…csv`, `Plot_00170D0000316274_…csv`) | Both motes reported every 5 min all night: 230 and 233 readings, longest gap 10–10.5 min (6 and 4 single missed readings). **No reboot gap around 03:30 EST (08:30 UTC).** BAM plot times are UTC. |
| 6b | 12/10 18:02 (job 8bfaa72c) | Logger running, `/etc/cron.d/testlogger` written (@reboot). First lines in `/home/root/logs/test_signal.log` at 18:02:05 and 18:03:05. "running: 0 proc" is wrong: e335 has no `pgrep`. **Started late:** the antenna was first removed ~17:03 before the logger was running, then put back ~17:30–18:00 to start it. |
| 7 | **12/10 18:09** (13:09 EST) | Antenna removed (second time); gateway left on the bench for the overnight run. |
| 8 | 12/10 18:08 → 12/14 (flash log `logs/home_root_logs/test_signal.log`, `test_syslog_*.log`) | **Pass.** RSRP −77 → −135/−140 dBm and SNR +15 → −7 dB within one minute at 18:08; ppp0 down 18:09. Modem stayed on USB; `modem_watchdog.sh` power-cycled it every 5 min (~288 a day), each time followed by `ofonod: Could not create org.ofono.NetworkRegistration interface`. `log.txt` RSSI 0 / "Network state is idle" on every record |
| 9 | 12/10 18:06 → 12/14 14:46 (concentrator logs) | Last `Reading PUSHED TO ACS!` at 18:06:06; **none** in `test_concentrator_1211_0331.log` or `_1212_0331.log`. BAM not checked |
| 10 | 12/11–12/14 | **`ping_watchdog.sh` rebooted e335 at 03:30 every night: 12/11 03:31, 12/12 03:31, 12/13 03:31, 12/14 03:30** (`Powered_on` records in `log.txt`; orderly shutdown from 03:30:01 in the saved syslogs). **No app hang or reset between reboots:** 0 `SW Reseting`, 0 `Too many failed sockets` in the overnight logs. The flash logger stopped at 12/13 03:29 and did not restart: its script `/home/root/logs/testlogger.sh` was gone (logs dir changed 12/13 00:03, probably the 00:02 archive job) |
| 11 | 12/14 ~14:35 | Bag removed. ppp0 up **14:37:17** (`10.104.77.131`, mtu 1420) |
| 12 | 12/14 14:37 → 22:54 (serial console; `logs/var_log_20261214/`, `logs/serial_poll_20261214.csv`) | **Pass: recovered with no manual reboot and no app restart** (same boot `db335b66…` from 03:30 to 22:54, at least). 13 `Sock Recv ERROR` 14:40–14:46, then **first `Reading PUSHED TO ACS!` at 14:46:30**, then 20–24 pushes an hour every hour to 22:54 (0–7 `Sock Recv ERROR` an hour). ppp0 dropped and came back 4 times, down 4–5 min each (5-min `modem_watchdog.sh` cycle): 18:20, 19:46, 19:50, 21:16; pushes kept going in those hours. Motes in BAM not checked. **Time from ppp0 up to first ACS push: 9 min** |
| 12b | 12/14 22:54 → 12/15 13:15 (serial poll; `/home/root/logs/log.txt` read 12/15 13:15) | **Pass: no 03:30 reboot with the link up.** No `Powered_on` record on 12/15 before 12:42; `log.txt` RSSI 100 at 00:00, 06:00 and 12:00. Last good poll 00:49 (same boot `db335b66…`, up 21:16, ppp0 reconnected a 5th time, `10.101.9.124`); the serial adapter then hung 00:54–12:52, so 03:30 was confirmed from `log.txt`. **12:42:42 reboot = manual power cycle** (user, while recovering the adapter); after it ppp0 up `10.102.100.188` and the console at a login prompt. A second **manual reboot** by the user between 13:15:37 (last good poll, up 25 min) and ~13:21. No unexplained reboot after signal restore |
| 13 | 12/16 17:00 (serial console, CLI pipe; `logs/motelist_20261216_1700.txt`) | **NetID 8000. 13 motes listed** (3 on 12/10). App up 1219 s (pid 337); boot `73cceec5…`, up since ~16:39 (cause not recorded). **Reporting (state 1, updated within 6 min):** `…31:62:74` 1.04.00, `…31:61:96` 1.04.00, `…68:49:22` 3.01.03, `…31:5C:E3` 1.04.00, `…31:5D:D1` 1.04.00. **Joined, nothing since app start** (state 1, no version; see note 6): `…31:5D:DF`, `…31:5C:E8`, `…31:5D:CB`, `…59:C2:3E`, `…59:C2:07`. **Not joined (state 0):** `…59:C2:3F`, `…31:5C:CE`, `…31:5D:F1`. All MACs `00:17:0D:00:00:…`. Reboot watch started 17:05 (`logs/serial_poll_20261216.csv`, 5-min serial poll; times there are laptop clock, EST): same boot and app pid through 17:15, then **no data**: the laptop suspended 12/16 17:17 → 12/17 15:44 and the CP2102N adapter dropped off USB on resume, so every poll from 15:47 is "no reply". Whether e335 rebooted overnight is not known |

## Conclusion

1.2.1-3 came through about 4 days with no cellular signal without hanging. The app never reset or hung. `modem_watchdog.sh` power-cycled the modem every 5 min,
and `ping_watchdog.sh` rebooted e335 every night at 03:30, which did nothing to bring the link back while the antenna was covered.
Once the signal returned, e335 re-registered, brought ppp0 up at mtu 1420 and was pushing readings to ACS again 9 min later, with no manual action.
So this test does not reproduce 22:41's 12/06 hang: losing the signal alone doesn't hang 1.2.1-3.

Still open: check motes in BAM for 12/14 onwards, and find out why ppp0 dropped and reconnected 5 times in the 10 h after restore.
Confirmed 12/15: with the link up, `ping_watchdog.sh` did **not** reboot e335 at 03:30; it stayed up from 12/14 03:30 until a manual power cycle at 12/15 12:42.

## Telit portal (SIM 89014104272535259233, saved 12/15 19:49 UTC)

Saved page: `logs/telit/telit_portal_20261215.mhtml`. Its two tables, first page only (20 rows each), are in
`logs/telit/usage_records_20261215.csv` and `logs/telit/radius_events_20261215.csv`. All times UTC.

- **SIM:** AT&T, rate plan Optimus 30304 Data, APN 30304.mcs, MSISDN 5337449804, IMEI 353081090835151, tagged to Max MAC 00:10:EC:01:E3:35.
  Month to date: 68.68 MB. The portal last synced usage at 12/14 08:08 ET.
- **Data use about 10 MB/day.** 400–540 KB per hour on 12/10 before the bag, and about 430 KB per hour in the 12/15 sessions.
  That is about 4× the 2.5 MB/day hoped for on 22:41 with the same build, so 1.2.1-3 alone doesn't bring usage down to that level.
- **Usage records stop at 12/10 18:47**, about 40 min after the bag went on (18:08). None have been published since the 12/14 sync.
- **RADIUS sessions on 12/15 match the manual reboots:**
  - 12:53, 12:57, 13:02: three sessions that ended with 0 KB, while the modem reconnected after the 12:42 power cycle.
  - 13:02:55–13:19:49: 170 KB, ended by the second reboot (log.txt `Powered_on` 13:17:58).
  - 13:19:57–18:00:03: 2,004 KB, ended "User Request".
  - 18:00:09 onwards: open, 415 KB by 19:00.
- **18:00:03 session end** came one second after the 6-hourly RSSI/NetState job (log.txt 18:00:02). The 12/14 drops (18:20, 19:46, 19:50, 21:16)
  weren't on the hour, so this may be chance; check whether that job makes ppp0 reconnect.
- Next: export the full RADIUS event list (983 rows) from the portal and match each Start/End against the ppp0 drops.

## Serial console notes (12/14)

- The console was used as `sudoroot` → `sudo` root. A Ctrl-D sent while probing dropped it back to the `sudoroot` prompt; `sudo` needs the password.
- **The laptop's CP2102N adapter hung four times** (12/14 16:28–22:42, ~22:53, 12/15 00:54–12:52, and again ~5 min after that replug; while running `tools/gw.py` every 5 min): no bytes at all, and a serial break
  failed with `cp210x ttyUSB0: failed set request 0x5 status: -32`. Replugging the adapter fixed it every time; the gateway was unaffected.
  If the console goes silent, replug the adapter before suspecting the gateway, and swap the adapter before an unattended run.
- `grep -r` over `/service` hangs the console (it blocks on a FIFO).
- `/etc/check_uptime.sh` has broken shell (`[ !-z $UPTIME]`, `awk -F'( |,:)'`), so its 30-day reboot most likely never runs.
- Logs pulled over serial on 12/14 (tar.gz + base64, md5 checked): `logs/var_log_20261214/` (tmpfs `/var/log`, boot from 12/14 03:30),
  `logs/home_root_logs/` (flash logger output, `log.txt` and archives), `logs/home_root_bash_history.txt` (no credentials),
  `logs/serial_poll_20261214.csv` (boot ID, uptime, ppp0, ping every 5 min, 12/14 14:42 → 12/15 12:48; last good poll 12/15 00:49,
  same boot `db335b66…`, up 21:16, ppp0 `10.101.9.124`, a 5th reconnect since restore; from 00:54 the adapter hung a third time, so the 12/15 03:30 check was not seen live).

### Console lockups (12/14–12/15)

**Did e335 keep sending to ACS while the console was locked?**

| Console silent (UTC) | Sending to ACS? | Evidence |
|---|---|---|
| 12/14 16:28 – 22:42 | Yes, confirmed | `concentrator.log`: 20–24 readings pushed every hour throughout |
| 12/14 ~22:53 | Yes, confirmed | Pushes at 22:47 and 22:50; same boot ID and uptime afterwards |
| 12/15 00:54 – 12:42 | Probably, not proven | No reboot until the manual power cycle at 12:42; RSSI 100 at 06:00 and 12:00. The power cycle wiped `/var/log` (tmpfs), so the concentrator log for those hours is lost. Check BAM or the full Telit RADIUS export. |
| 12/15 ~13:25 onwards | Very likely | Telit: steady ~430 KB/h from 13:20 to 19:00, the normal sending rate |

**Cause: the laptop-to-gateway serial link, not the gateway.**
- During every lockup the gateway kept running and logging with no reboot; replugging only the USB adapter brought the console back each time.
- Laptop side is clean: no USB errors in the kernel log apart from the break stall, and USB autosuspend is off for the adapter
  (`power/control=on`, CP2102N serial `4e825fdb…`, full speed on bus 1-1.3).
- **Clue:** the gateway's echo of commands sometimes came back with doubled characters (`loog.txt`, `DOONE`, `sscript`, `ddiag`) while the
  commands themselves ran correctly, so the corruption is on the gateway → laptop (RX) line. That points to signal integrity (loose ground,
  long leads, level mismatch), which can also wedge a CP2102N until it is replugged. Not proven.
- The 12/15 ~13:25 lockup was self-inflicted: `Diagnostic_App` run under `script` without a real terminal left the console stuck in the app,
  not a hung adapter. Run `Diagnostic_App` only interactively (picocom), and leave it with `Exitapp`.

**To try:** check the console cable's ground is seated and keep leads short; swap to another adapter (ideally FTDI-based) and see whether the
lockups and doubled characters stop; unplug the adapter from the gateway when not in use.

### RSSI reporting and the modem watchdog (read from e335 12/15)

**How RSSI is recorded** (`/etc/cron.d/rssi.cron`, `/home/root/scripts`):
- `0 */6 * * *` `reportRSSI.bash` → `common/getOfonoRSSI.bash` asks oFono (`org.ofono.NetworkRegistration.GetProperties`, `Strength`) and appends
  `{"RSSI":"<n>","DateTime":"<date>"}` to `/home/root/logs/log.txt` (flash). Nothing is posted at that point.
- `2 0 * * *` `send_data.bash` checks REST once (`checkRestService.bash`), `curl`s every line of every file in `/home/root/logs` to `/insert_data`,
  then moves each file to `archived/<name>_<date>.txt`.

**What the modem watchdog does** (`/etc/crontab`, `*/5` `/etc/modem_watchdog.sh`): if `ppp0` is missing or has no `P-t-P`, it runs
`/etc/reset-modem.sh`. That script stops oFono, toggles the modem's power line (GPIO 82) twice with 6 s waits, restarts oFono, sleeps 60 s and
runs `activate-context`. About 1½–2 minutes in all.

**Does RSSI get lost?** Mostly no:
- A 6-hourly reading taken during a reset gets no answer from oFono, and `getOfonoRSSI.bash` writes an empty answer as **0**. So the reading is
  recorded as 0, not dropped. **A 0 means "no reading", not necessarily "no signal".** Check it against the per-minute signal log, `ppp0` or Telit.
- `log.txt` is on flash, so readings survive modem resets and reboots. If REST can't be reached at 00:02, `send_data.bash` exits and keeps the file for the next day.

**Where it can be lost:**
1. **`send_data.bash` doesn't check each `curl`.** After the one REST check it posts every line and archives the file whatever happened. If the link
   drops mid-upload (for example a watchdog reset at 00:05), the remaining lines never reach REST. They stay in `/home/root/logs/archived/` and are never re-sent.
2. **Nothing between the 6-hourly readings is recorded.** Short drops or watchdog resets that recover in between leave no trace in `log.txt`;
   none of the 5 `ppp0` reconnects on 12/14 appear there.

So if REST is missing RSSI days for a gateway, look in that gateway's `/home/root/logs/archived/` before assuming the readings weren't taken.
