#!/bin/sh
# Read-only: print the SIM's phone number (oFono SubscriberNumbers) and ICCID (CardIdentifier).
for m in $(dbus-send --system --print-reply --dest=org.ofono / org.ofono.Manager.GetModems | grep -o 'object path "[^"]*' | cut -d'"' -f2); do
  dbus-send --system --print-reply --dest=org.ofono "$m" org.ofono.SimManager.GetProperties | grep -A3 -E 'SubscriberNumbers|CardIdentifier'
done
