  East Dubuque Nitrogen Fertilizers: MaxGateway status, Mon 30 Nov 2026, 9:30 AM CT

  Status: sensor outage. No tank data since Sun 29 Nov, 3:26 PM CT (about 18 hours).

  Impact
  - All 21 wireless sensors at the site show "Missed Readings" on the Airgas dashboard.
  - 18 of them stopped within 6 minutes of each other on Sunday afternoon. The other 3 had already been silent before Sunday: 1 since 19 Nov and
    2 since 30 Sep.
  - Other Dubuque-area customers are reporting normally, so this is limited to this site.

  Gateways

  ┌────────────────────────────┬───────────┬──────────────┬───────────────┬────────────────────────────────────────────────────────────────┐
  │            Unit            │ Location  │     SIM      │ AT&T session  │                   Last report to our server                    │
  ├────────────────────────────┼───────────┼──────────────┼───────────────┼────────────────────────────────────────────────────────────────┤
  │ 00:10:ec:02:21:f0          │ not       │ 577-612-0327 │ Active        │ Signal readings stopped 21 Nov. It last answered a command     │
  │                            │ listed    │              │               │ after 24 Nov                                                   │
  ├────────────────────────────┼───────────┼──────────────┼───────────────┼────────────────────────────────────────────────────────────────┤
  │ 00:10:ec:02:22:5b          │ Inlet #1  │ 544-523-5894 │ Active        │ 19 Nov                                                         │
  ├────────────────────────────┼───────────┼──────────────┼───────────────┼────────────────────────────────────────────────────────────────┤
  │ 00:10:ec:02:22:41 (old     │ SB6/Lab   │ 525-330-0151 │ Not in        │ n/a                                                            │
  │ unit)                      │           │              │ session       │                                                                │
  └────────────────────────────┴───────────┴──────────────┴───────────────┴────────────────────────────────────────────────────────────────┘

  What we know
  - Both active gateways still have a cellular data session with AT&T, but no sensor data is coming through. The cellular link doesn't appear to
    be the cause.
  - The likely cause is at the site: the gateway software, the sensor wireless network, or power to the gateways or sensors.
  - When the gateways were last reporting, their cellular signal was good (−63 dBm).
  - We texted both gateways at about 9:20 AM CT to request a check-in. Neither has responded yet.

  Next steps
  1. Remote: we've asked AT&T for the last data usage on both SIMs, to confirm whether the gateways are still sending anything.
  2. On site: check power to both MaxGateway units and the sensor network radio, then power-cycle the gateways.
  3. After it reconnects: collect the gateway logs from around 3:26 PM CT Sunday to find the cause.

  Contact: [name / phone]

