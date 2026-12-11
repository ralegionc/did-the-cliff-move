#!/usr/bin/env bash
# Block until the machine has been quiet (total CPU < 25%) for two consecutive one-minute checks.
quiet=0
while [ $quiet -lt 2 ]; do
  load=$(powershell -NoProfile -Command "[int](Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 5 -MaxSamples 3 | Select-Object -ExpandProperty CounterSamples | Measure-Object CookedValue -Average).Average")
  if [ "${load:-100}" -lt 25 ]; then quiet=$((quiet+1)); else quiet=0; fi
  echo "$(date +%H:%M) load ${load}% quiet=${quiet}"
  [ $quiet -lt 2 ] && sleep 60
done
