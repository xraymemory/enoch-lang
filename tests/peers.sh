#!/bin/sh
# Only stages local peers. They own their ports, retry limits, packet
# checks, process timeouts and exit statuses. Each accepts a finite script.
set -eu
d=$1
runner=${2:-}
out=$(mktemp -d "$d/test-peers.XXXXXX")
read_port() {
    attempts=0
    until [ -s "$1" ]; do
        attempts=$((attempts + 1))
        if [ "$attempts" -gt 200 ]; then echo 'peer failed to start' >&2; return 1; fi
        sleep 0.01
    done
    IFS= read -r port < "$1"
    case "$port" in ''|*[!0-9]*) cat "$1" >&2; return 1;; esac
    printf '%s\n' "$port"
}
run_peer() {
    if [ -n "$runner" ]; then
        env -i PATH=/nonexistent "$runner" "$@"
    else
        env -i PATH=/nonexistent "$@"
    fi
}
run_peer "$d/udp" serve > "$out/datagram" &
peer=$!
run_peer "$d/udp" client "$(read_port "$out/datagram")"
wait "$peer"
run_peer "$d/dns" tcp > "$out/stream" &
stream=$!
port=$(read_port "$out/stream")
run_peer "$d/dns" udp "$port" > "$out/resolver" &
resolver=$!
test "$(read_port "$out/resolver")" = "$port"
run_peer "$d/dns" client "$port"
wait "$resolver"
wait "$stream"
run_peer "$d/client" serve > "$out/upload" &
peer=$!
run_peer "$d/client" post "$(read_port "$out/upload")"
wait "$peer"
if [ -n "$runner" ]; then
    env -i PATH=/nonexistent "$runner" "$d/web" 0 1 > "$out/web" 2>&1 &
else
    env -i PATH=/nonexistent "$d/web" 0 1 > "$out/web" 2>&1 &
fi
server=$!
cleanup_web() {
    kill -TERM "$server" 2>/dev/null || :
    wait "$server" 2>/dev/null || :
}
trap cleanup_web EXIT
trap 'exit 1' HUP INT TERM
n=0
until grep -q 'workers)' "$out/web"; do
    n=$((n+1))
    if [ "$n" -ge 200 ]; then cat "$out/web"; exit 1; fi
    sleep 0.01
done
port=$(sed -n 's/^enoch listening on 127\.0\.0\.1:\([0-9]*\).*/\1/p' "$out/web")
run_peer "$d/client" web "$port"
