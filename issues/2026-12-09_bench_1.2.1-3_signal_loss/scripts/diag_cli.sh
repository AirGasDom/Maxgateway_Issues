#!/bin/bash
# Diagnose a hung CLI-pipe job (e.g. motelist.sh blocked opening /tmp/ConcCLI_IN).
# Lists processes blocked opening a FIFO (wchan wait_for_partner) and kills them,
# except the app itself and the cli_out.log reader (both block there normally).
svstat /service/concentrator
P=$(pgrep -o Concentrator); echo "app=$P"
[ -n "$P" ] && ls -l /proc/$P/fd 2>/dev/null | grep -o "ConcCLI_[A-Z]*" | sort | uniq -c | sed 's/^/app fd /'
for w in /proc/[0-9]*/wchan; do
  grep -q wait_for_partner "$w" 2>/dev/null || continue
  p=${w#/proc/}; p=${p%/wchan}; c=$(tr '\0' ' ' < /proc/$p/cmdline | cut -c1-60)
  case "$c" in *Concentrator*|*"cat /tmp/ConcCLI_OUT"*) echo "fifo-wait ok $p: $c";;
    *) echo "STUCK killed $p: $c"; kill $p;; esac
done
ls -l /home/root/logs/ 2>/dev/null | grep -E "motelist|cli_out" | awk '{print $5, $6, $7, $8, $9}' | tail -4
