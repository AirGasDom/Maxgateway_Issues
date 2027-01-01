# Understanding the mote-to-ACS data flow

A reading guide for [`maxgateway_dataflow_mote_to_acs.html`](../maxgateway_dataflow_mote_to_acs.html).
Follow one reading from mote to ACS and back, and ignore everything else on the first pass.

## The core idea

```
mote → mesh → manager radio → [concentrator app] → ppp0/modem → AT&T → ACS
  ↑                                                                    │
  └────── ACK only after ACS accepts ◄── OUT_DATA queue ◄── reply ─────┘
```

- **The gateway is a translator.** It takes a radio packet, queues it, and turns it into an HTTPS request.
- **The ACK is end to end.** If ACS never accepts the reading, the mote gets no ACK and resends later.
- **ACS can't push commands.** The gateway polls with `getMessages` every 15 min, or every 30 s for an
  hour after an ACS message. A `getMessages` SMS forces a poll.

## Read it in four passes

1. **Uplink, boxes 1–9:** follow one pressure reading. Spend most of the time on box 4, the concentrator
   app, where a reading is received, queued, built and sent.
2. **Return path:** how ACKs and commands get back to the mote.
3. **Red markers and the "Where readings get lost" table:** the useful part for bug work.
4. **Side channels:** SMS, RSSI scripts, REST `:9080` and RPM updates. They aren't in the reading path,
   but they share the same cellular link.

## Narrowing down a fault

| What you see | Look at |
|---|---|
| Some motes missing, others fine | Mesh (marker 1) |
| `NOTIF Queue Full` in the log | Queue (2), usually a sign that the uplink is slow |
| All motes at a site missing, `Too many failed sockets` | Send (3) |
| Intermittent send failures with strong signal | MTU (4) |
| Nothing reaches ACS or REST | Modem or carrier (5) |

Sends get up to 3 tries, 30 s apart, and the incoming queue holds only 8 packets. So a bad cellular link
can look like a mote problem.

## Going deeper in the code

Line references are the HTML page's, for CellularConcentratorApp source `59db695`. Read in this order:

1. `smartMesh.c:381`: packet arrives
2. `comm.c:4518`: dispatch
3. `comm.c:1061`: build the reading request
4. `comm.c:2116`: send and retry
5. `comm.c:5184`: ACK back to the mote

## Out-of-date details in the HTML page

Compared with the issue index in [`README.md`](../README.md), as of 2027-01-01:

- The page says three E Dubuque motes are silent; all 21 were reporting as of 2026-12-15.
- The page says concentrator 1.2.1-3 fixed the MTU failures. The socket-errors issue is still open, and a
  Dubuque gateway hung after 4 days on 1.2.1-3, so don't treat that version as a complete fix.
