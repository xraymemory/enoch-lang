#!/bin/sh
# All requests and checks live in the Enoch program. The shell provides
# independent processes, an OS-assigned loopback port and peer cleanup.
set -eu
umask 077
dir=${1:?expected a private build directory}
runner=${2:-}
work=$(mktemp -d "$dir/traffic.XXXXXX")
binary="$dir/web-buffers"
run_buffer_peer() {
    if [ -n "$runner" ]; then
        exec env -i PATH=/nonexistent "$runner" "$binary" "$@"
    fi
    exec env -i PATH=/nonexistent "$binary" "$@"
}
server=
kids=
stop_buffer_peers() {
    if [ -n "$server" ]; then
        kill -TERM "$server" 2>/dev/null || :
        wait "$server" 2>/dev/null || :
    fi
    for pid in $kids; do wait "$pid" 2>/dev/null || :; done
}
trap stop_buffer_peers EXIT
trap 'exit 1' HUP INT TERM
run_buffer_peer serve >"$work/listener.log" 2>&1 &
server=$!
tries=0
until [ -s "$work/listener.log" ]; do
    kill -0 "$server" 2>/dev/null || exit 1
    tries=$((tries+1))
    if [ "$tries" -gt 500 ]; then echo 'No ephemeral test port' >&2; exit 1; fi
    sleep 0.01
done
port=$(sed -n 's/^enoch listening on 127\.0\.0\.1:\([0-9]*\).*/\1/p' "$work/listener.log")
case "$port" in ''|*[!0-9]*) cat "$work/listener.log" >&2; exit 1;; esac
sample_buffers() {
    if [ -r "/proc/$server/smaps_rollup" ]; then
        printf '%s\t' "$1"
        awk '/^VmSize:/{print "virtual-KiB\t"$2}' "/proc/$server/status"
        awk '/^Rss:|^Anonymous:/{print $1"\t"$2}' "/proc/$server/smaps_rollup"
    fi
}
sample_buffers start
# The delayed large reader overlaps table growth. The unread request
# content for each other client is unique, including values with NUL.
run_buffer_peer stress "$port" &
kids=$!
i=1
while [ "$i" -le 96 ]; do
    bytes=$((4+(7*i)%67))
    case "$i" in 1) bytes=16;; 2) bytes=17;; 3) bytes=8191;; esac
    run_buffer_peer tag "$port" "$i" $((600+(37*i)%500)) "$bytes" &
    kids="$kids $!"
    i=$((i+1))
done
sample_buffers open
for pid in $kids; do wait "$pid"; done
kids=
sample_buffers drained
(run_buffer_peer stress "$port")
sample_buffers final
echo 'ok concurrent tagged clients and delayed readers across table growth and shrinkage'
