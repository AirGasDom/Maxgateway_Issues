#!/bin/bash
# Flash logger for the outage: a signal line every minute, plus copies of concentrator.log and syslog, all under /home/root/logs.
# Survives reboots via /etc/cron.d/testlogger (@reboot). Stop with: rm /etc/cron.d/testlogger; pkill -f testlogger.sh
L=/home/root/logs; T=$L/testlogger.sh
cat > $T <<'EOS'
#!/bin/bash
L=/home/root/logs; B=$(date -u +%m%d_%H%M)
echo "=== boot/start $(date -u) up $(cat /proc/uptime)" >> $L/test_signal.log
tail -n0 -F /var/log/concentrator.log >> $L/test_concentrator_$B.log 2>/dev/null &
tail -n0 -F /var/log/syslog /var/log/messages >> $L/test_syslog_$B.log 2>/dev/null &
while true; do
  S=$(qmicli -d /dev/cdc-wdm0 --nas-get-signal-info 2>&1 | grep -E "RSRP|RSRQ|SNR" | grep -o -- "-\?[0-9.]* d[Bb]m\?" | tr '\n' ' ')
  echo "$(date -u '+%m/%d %H:%M:%S') ofono=$(bash /home/root/scripts/getOfonoRSSI.bash 2>/dev/null) qmi=[$S] ppp0=$(ip link show ppp0 2>/dev/null | grep -o 'mtu [0-9]*' || echo down) app=$(svstat /service/concentrator | grep -o 'up (pid [0-9]*) [0-9]* seconds\|down.*')" >> $L/test_signal.log
  sleep 60
done
EOS
chmod +x $T
echo "@reboot root sleep 30; setsid $T >/dev/null 2>&1" > /etc/cron.d/testlogger
pgrep -f testlogger.sh >/dev/null || setsid nohup $T >/dev/null 2>&1 < /dev/null &
sleep 65; echo "running: $(pgrep -f testlogger.sh | wc -l) proc"; tail -2 $L/test_signal.log | cut -c1-200
