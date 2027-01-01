"""Version facts entered by hand. Every correction to a gateway's version belongs in this file.

Keys are the full MAC, lower case, no colons.
"""

# Newest facts: confirmed after the last REST refresh (12/12). These win over every other source, in every table.
# After a refresh that picks one up, delete it here.   key: (version, date, note)
CONFIRMED = {
    '0010ec020858': ('1.1.7-r19', '2026-12-14',
                     'test unit: 1.2.1-3 -> 1.1.7-r19 -> 1.0.4-r51 -> 1.1.7-r19 on 12/14 (REST result 1825559)'),
}

# Changes to the workbook's Version sheet (12/08), applied on import (sources: REST results and findings.txt).
VERSION_SHEET = {
    '0010ec01e335': {'rpm_concentrator': '1.2.1-3', 'App': 'V 1.01.08', 'Version as of': '46365',
                     'Flag': 'Bench; 1.2.1-3 reinstalled 12/09 (REST result 1820603) for the signal-loss test'},
    '0010ec022241': {'rpm_concentrator': '1.2.0-4', 'App': 'V 1.01.08', 'Version as of': '46365',
                     'Flag': 'Downgraded 1.2.1-3 -> 1.2.0-4 on 12/09; RSSI_FIX and remote-command kept'},
    '0010ec0221f0': {'rpm_concentrator': '1.1.7-r19', 'App': 'V 1.01.07', 'Version as of': '46364',
                     'Flag': 'Rolled back 1.2.0-4 -> 1.1.7-r19 on 12/08 (REST result 1820484); quiet since 11-21; '
                             'RSSI_FIX/remote-command removal unconfirmed'},
}

# Exact update dates from the issue notes, used by refresh.   key: (date, detail, source)
UPDATE_NOTES = {
    '0010ec022241': ('2026-12-09', '1.2.1-3 -> 1.2.0-4 downgrade (upgraded 1.2.0-4 -> 1.2.1-3 on 12/02)', 'findings'),
    '0010ec01e335': ('2026-12-09', '1.2.1-3 reinstalled (12/07 rolled back to 1.2.0-4, 12/08 upgraded to 1.2.1-3)', 'findings'),
    '0010ec0221f0': ('2026-12-08', '1.2.0-4 -> 1.1.7-r19 rollback', 'findings'),
}

# 12/11 rollback to 1.1.7-r19 (commit 2d76a19, versions/queued_rollback.tsv)
ROLLBACK_FIRST_ID = 1823403         # first REST record of 12/11 (22:41 RSSI, 00:00 CST)
ROLLBACK_FAILED = {'0010ec0221eb', '0010ec0221fb'}

# Phone numbers known before the SIM job answers: Telit pages, issue notes, gateways' own Phone_Number records.
PHONES = {
    '0010ec01e335': ('5337449804', 'notes (bench SIM)'),
    '0010ec0221f0': ('5776120327', 'Telit / rec 1781819'),
    '0010ec02225b': ('5445235894', 'Telit'),
    '0010ec022241': ('5253300151', 'Telit / notes'),
    '0010ec022234': ('5448292971', 'Telit'),
    '0010ec020865': ('5662871162', 'Phone_Number record'),
    '0010ec022219': ('5005661494', 'Phone_Number record (earlier: 5332160230)'),
}
