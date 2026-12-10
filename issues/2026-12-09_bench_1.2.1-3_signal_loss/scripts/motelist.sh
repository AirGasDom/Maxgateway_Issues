#!/bin/bash
# Mote list from the concentrator CLI (connect line first, then MoteList; note 3).
# Can't hang: every FIFO write is under timeout, and the cli_out.log reader is
# paused while we read so it doesn't split the reply. Restarts that reader (SIGPIPE guard).
# e335 has no pgrep/pkill: processes are found by scanning /proc/*/cmdline.
I=/tmp/ConcCLI_IN; O=/tmp/ConcCLI_OUT; F=/home/root/logs/motelist_$(date +%m%d_%H%M).txt
pids() { for c in /proc/[0-9]*/cmdline; do p=${c#/proc/}; p=${p%/cmdline}; [ $p = $$ ] && continue
  tr '\0' ' ' < $c 2>/dev/null | grep -q -- "$1" && echo $p; done; }
svstat /service/concentrator | grep -q ": up" || echo "WARN app not up"
[ -p $O ] || { rm -f $O; mkfifo $O; }
for p in $(pids "cli_out.log") $(pids "cat $O"); do kill $p 2>/dev/null; done
timeout 15 cat $O > $F 2>&1 &
sleep 1
w() { timeout 5 sh -c "echo '$1' > $I" || echo "TIMEOUT writing '$1' (app not reading $I)"; }
w hello; sleep 3; w MoteList; wait
echo "mac ver proto state:"
awk -F'\t' '$4 ~ /:/ {printf "%s %s p%s s%s\n", $4, $2, $3, $5}' $F
setsid nohup sh -c "while true; do cat $O >> /home/root/logs/cli_out.log; done" >/dev/null 2>&1 < /dev/null &
echo "full: $F ($(wc -c < $F) bytes)"
