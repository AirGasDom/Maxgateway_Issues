#!/bin/bash
# Mote list from the concentrator CLI (connect line first, then MoteList). Keeps a reader on the CLI pipe (SIGPIPE guard, note 3).
O=/tmp/ConcCLI_OUT; F=/home/root/logs/motelist_$(date +%m%d_%H%M).txt
[ -p $O ] || { rm -f $O; mkfifo $O; }
pkill -f "cat $O" 2>/dev/null
timeout 12 cat $O > $F 2>&1 &
sleep 1; echo "hello" > /tmp/ConcCLI_IN; sleep 3; echo "MoteList" > /tmp/ConcCLI_IN; wait
echo "mac ver proto state:"
awk -F'\t' '$4 ~ /:/ {printf "%s %s p%s s%s\n", $4, $2, $3, $5}' $F
setsid nohup sh -c "while true; do cat $O >> /home/root/logs/cli_out.log; done" >/dev/null 2>&1 < /dev/null &
echo "full: $F"
