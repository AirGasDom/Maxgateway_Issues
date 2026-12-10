#!/bin/bash
# Summary of the overnight flash log (short enough for a job reply).
L=/home/root/logs; S=$L/test_signal.log
echo "samples: $(grep -c '^[0-9]' $S)  first: $(grep -m1 '^[0-9]' $S | cut -c1-14)  last: $(grep '^[0-9]' $S | tail -1 | cut -c1-14)"
echo "boots/starts: $(grep -c '^=== boot' $S)"; grep '^=== boot' $S | tail -3 | cut -c1-60
echo "ppp0 down samples: $(grep -c 'ppp0=down' $S)  first down: $(grep -m1 'ppp0=down' $S | cut -c1-14)  last down: $(grep 'ppp0=down' $S | tail -1 | cut -c1-14)"
echo "modem resets (usb re-attach): $(cat $L/test_syslog_*.log 2>/dev/null | grep -c 'converter now attached to ttyUSB0')"
echo "POST results:"; cat $L/test_concentrator_*.log 2>/dev/null | grep -o 'HTTP/1.0 [0-9]* [A-Za-z]*\|Sock Recv ERROR\|SW Reseting[^,]*' | sort | uniq -c | head -5
echo "last: $(tail -1 $S | cut -c1-160)"
