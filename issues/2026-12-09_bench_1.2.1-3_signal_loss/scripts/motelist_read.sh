#!/bin/bash
# Read-only: print the newest saved mote list (motelist.sh output) without touching the CLI pipes.
F=$(ls -t /home/root/logs/motelist_*.txt 2>/dev/null | head -1); echo "file: $F"
echo "mac ver proto state:"
awk -F'\t' '$4 ~ /:/ {printf "%s %s p%s s%s\n", $4, $2, $3, $5}' $F
echo "--- raw head:"; head -c 250 $F | tr '\t' ' '; echo
for t in pkill pgrep killall timeout setsid; do command -v $t >/dev/null && echo -n "$t:yes " || echo -n "$t:NO "; done; echo
