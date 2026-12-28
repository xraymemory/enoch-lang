#!/bin/sh
# OS staging only. Client validation, all timings and medians run in Enoch.
set -eu
d=build/web-test
env -i PATH=/nonexistent "$d/web" 0 1 >"$d/listener.log" 2>&1 &
server=$!
cleanup_server() {
    kill -TERM "$server" 2>/dev/null || :
    wait "$server" 2>/dev/null || :
}
trap cleanup_server EXIT
trap 'exit 1' HUP INT TERM
n=0
until grep -q 'workers)' "$d/listener.log"; do
    n=$((n + 1))
    if [ "$n" -ge 200 ]; then cat "$d/listener.log"; exit 1; fi
    sleep 0.02
done
port=$(sed -n 's/^enoch listening on 127\.0\.0\.1:\([0-9]*\).*/\1/p' "$d/listener.log")
test -n "$port"
for depth in 1 64 128; do
    env -i PATH=/nonexistent "$d/client" "$port" 512 "$depth" 9 > "$d/http-$depth.tsv"
    tail -1 "$d/http-$depth.tsv"
done
