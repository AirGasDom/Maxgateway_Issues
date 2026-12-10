#!/bin/bash
# One signal reading: oFono Strength, QMI LTE figures, ppp0 state, app state, last POST.
echo "time: $(date -u '+%m/%d %H:%M:%S') up $(uptime | sed 's/.*up *\([^,]*\),.*/\1/')"
echo "ofono: $(bash /home/root/scripts/getOfonoRSSI.bash 2>/dev/null)"
qmicli -d /dev/cdc-wdm0 --nas-get-signal-info 2>&1 | grep -E "RSSI|RSRQ|RSRP|SNR" | tr -s ' ' | tr '\n' ' '; echo
echo "ppp0: $(ip link show ppp0 2>/dev/null | grep -o 'mtu [0-9]*' || echo down)"
echo "app: $(svstat /service/concentrator)"
echo "post: $(grep -o 'HTTP/1.0 [0-9]* [A-Za-z]*' /var/log/concentrator.log | tail -1)"
