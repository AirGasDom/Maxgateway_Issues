#!/bin/bash
# Roll concentrator back to 1.1.7-r19 (same steps as 21:F0, job 0b2f70c1, 12/08), then remove RSSI_FIX and
# remote-command 120 s later. After that the gateway takes no more REST jobs. Full log: /home/root/rollback_1179.log
L=/home/root/rollback_1179.log
D="dnf -y --setopt=timeout=180 --disablerepo=oe-packages-vpn-dev,oe-package-local-dev"
{ echo "== before $(date)"; rpm -q concentrator RSSI_FIX remote-command
  echo "== downgrade"; $D install concentrator-1.1.7-r19 2>&1 | grep -v -i baseurl
  echo "== restart app"; svc -t /service/concentrator; sleep 100; svstat /service/concentrator
  grep -o "V [0-9]\.[0-9]*\.[0-9]*" /var/log/concentrator.log | tail -1; } > $L 2>&1
echo "before: $(sed -n 2p $L)"
grep -E "^(Downgraded|Upgraded|Error|Nothing)|Complete!" $L | head -3
echo "now: $(rpm -q concentrator)"; grep -E "^/service|^V " $L | tail -2
setsid nohup sh -c "sleep 120; dnf -y remove RSSI_FIX remote-command > /home/root/rollback_remove.log 2>&1; rpm -q concentrator RSSI_FIX remote-command >> /home/root/rollback_remove.log 2>&1" >/dev/null 2>&1 < /dev/null &
echo "removal of RSSI_FIX remote-command scheduled in 120 s"
