#!/bin/sh
# Launch two native peers. All protocol and failure assertions are Enoch.
set -eu
d=$1
server=
stop_stream_peer() {
    if [ -n "$server" ]; then
        kill -TERM "$server" 2>/dev/null || :
        wait "$server" 2>/dev/null || :
    fi
}
trap stop_stream_peer EXIT
trap 'exit 1' INT TERM HUP
env -i PATH=/nonexistent "$d/stream" serve >"$d/stream.log" 2>&1 &
server=$!
i=0
while [ ! -s "$d/stream.log" ]; do
    if ! kill -0 "$server" 2>/dev/null || [ "$i" -ge 250 ]; then
        cat "$d/stream.log"
        exit 1
    fi
    sleep 0.02
    i=$((i+1))
done
port=$(head -n 1 "$d/stream.log")
case "$port" in ''|*[!0-9]*) cat "$d/stream.log"; exit 1;; esac
env -i PATH=/nonexistent "$d/stream" client "$port"
wait "$server"
server=
tail -n 1 "$d/stream.log"
