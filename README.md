# MaxGateway issues

Unit: CellConcentrator `0010EC02086B` (app V 1.01.03), on the bench Pi via eth0 and `/dev/ttyUSB0`.

```
MaxGateway/
├── README.md                 this index
├── docs/bench-setup.md       Pi ↔ gateway wiring, network, console access
├── tools/gw.py               run a command on the gateway over serial
└── issues/
    └── <YYYY-MM-DD>_<slug>/
        ├── findings.md       symptom, tests, changes, status, next steps
        └── logs/             raw logs as captured (never edited)
```

## Issues

| Opened | Issue | Status |
|---|---|---|
| 2026-10-19 | [Socket errors / app resets](issues/2026-10-19_socket-errors/findings.md) | Open. Reflash (V 1.01.07) did not fix it; cellular MTU limit reconfirmed; next: replace SIM and retest |
| 2026-10-28 | [No cellular connection (0010EC022247)](issues/2026-10-28_no-cellular/findings.md) | Closed. Modem board not seated; reseated 10-28 (fix not verified, unit left the bench). `/misc/log` created |
| 2026-11-18 | [E Dubuque missed readings, ticket 2671 (0010EC022241 / 0010EC02225B / 0010EC0221F0)](issues/2026-11-18_missed_reading_dubuque/findings.txt) | Open, monitoring. 12-15: all 21 motes reporting; 22:41 on concentrator 1.2.0-4 since 12-09 (~6 days, vs a hang after 4 days on 1.2.1-3). Next: check ACS/REST history 12-09–12-15 for gaps, watch through ~12-22, move 22:41's logs to flash |
| 2026-12-09 | [Bench: concentrator 1.2.1-3 through total cellular signal loss (0010EC01E335)](issues/2026-12-09_bench_1.2.1-3_signal_loss/test_procedure.md) | Steps 0–12 done. No hang or app reset in ~4 days without signal; `ping_watchdog.sh` rebooted it at 03:30 each night. After restore (12/14 14:37) ACS pushes resumed in 9 min with no manual action, and no 03:30 reboot on 12/15; ppp0 dropped and reconnected 5 times. Next: check motes in BAM, find the cause of the ppp0 drops |
