#!/bin/sh
# The Enoch client validates delivery and actor state. This launcher starts
# isolated loopback owners and interrupts one between acknowledgment attempts.
set -eu
base=$1
work=$(mktemp -d "$base/recovery.XXXXXX")
owner=
other=
cleanup_nodes() {
    for pid in "$owner" "$other"; do
        if [ -n "$pid" ]; then
            kill -TERM "$pid" 2>/dev/null || :
            wait "$pid" 2>/dev/null || :
        fi
    done
}
trap cleanup_nodes EXIT
trap 'exit 1' HUP INT TERM
node_port() {
    count=0
    until grep -q '^ready ' "$1"; do
        count=$((count + 1))
        if [ "$count" -gt 500 ]; then cat "$1" >&2; return 1; fi
        sleep 0.01
    done
    awk -F'[ =]' '/^ready /{print $5; exit}' "$1"
}
env -i PATH=/nonexistent "$base/node" 2 0 4 "$work/b" new drop >"$work/b.log" &
other=$!
second=$(node_port "$work/b.log")
env -i PATH=/nonexistent "$base/node" 1 0 10 "$work/a" new normal 127.0.0.1 2 127.0.0.1 "$second" >"$work/a.log" &
owner=$!
env -i PATH=/nonexistent "$base/check" pair "$(node_port "$work/a.log")" "$second"
wait "$owner"
owner=
wait "$other"
other=

env -i PATH=/nonexistent "$base/node" 1 0 3 "$work/a" resume >"$work/restart.log" &
owner=$!
env -i PATH=/nonexistent "$base/check" resume "$(node_port "$work/restart.log")"
wait "$owner"
owner=

env -i PATH=/nonexistent "$base/node" 1 0 50 "$work/lost" new drop >"$work/lost.log" &
owner=$!
env -i PATH=/nonexistent "$base/check" lost "$(node_port "$work/lost.log")"
kill -TERM "$owner"
wait "$owner" 2>/dev/null || :
owner=
env -i PATH=/nonexistent "$base/node" 1 0 3 "$work/lost" resume >"$work/recovery.log" &
owner=$!
env -i PATH=/nonexistent "$base/check" recovered "$(node_port "$work/recovery.log")"
wait "$owner"
owner=
