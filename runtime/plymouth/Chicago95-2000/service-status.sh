#!/bin/sh
# Sample running jobs while the splash is visible. Several can run in parallel.
export LC_ALL=C SYSTEMD_COLORS=0
previous=
while plymouth --ping; do
    jobs=$(systemctl list-jobs --plain --no-legend --no-pager) || break
    message=$(printf '%s\n' "$jobs" | awk '
        $2 ~ /\.service$/ && $2 !~ /^(plymouth-|chicago95-service-status\.service$)/ && $4 == "running" {
            if ($3 == "start") { print "Starting " $2; exit }
            if ($3 == "stop")  { print "Stopping " $2; exit }
        }')
    if [ "$previous" != "$message" ]; then
        if [ -n "$previous" ]; then plymouth hide-message --text="$previous" || break; fi
        if [ -n "$message" ]; then plymouth display-message --text="$message" || break; fi
        previous=$message
    fi
    sleep 0.25
done
if [ -n "$previous" ]; then plymouth hide-message --text="$previous" 2>/dev/null || :; fi
