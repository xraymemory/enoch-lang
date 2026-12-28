#!/bin/sh
# Start independent Enoch peers on an OS-assigned loopback port. No
# runtime toolchain, account, environment credential or external listener.
set -eu
umask 077
compiler=${1:-./bin/enochc}
parent=${2:-./build}
runner=${3:-}
mkdir -p "$parent"
work=$(mktemp -d "$parent/rpc-peer.XXXXXX")
server=
stop_rpc_fixture() {
    if [ -n "$server" ]; then
        kill -TERM "$server" 2>/dev/null || :
        wait "$server" 2>/dev/null || :
    fi
    if [ -d "$work" ]; then
        printf 'RPC test evidence retained in %s\n' "$work" >&2
    fi
}
trap stop_rpc_fixture EXIT
trap 'exit 1' HUP INT TERM

run_rpc_fixture() {
    if [ -n "$runner" ]; then
        env -i PATH=/nonexistent "$runner" "$@"
    else
        env -i PATH=/nonexistent "$@"
    fi
}

for fixture in platform-jsonrpc platform-httpapp; do
    program="$work/$fixture"
    if [ "$compiler" = --prebuilt ]; then
        program="$parent/$fixture"
    else
        "$compiler" build "tests/$fixture.en" --keep-all -o "$program"
    fi
    run_rpc_fixture "$program"
    if [ -n "$runner" ]; then
        env -i PATH=/nonexistent "$runner" "$program" serve > "$work/peer.log" &
    else
        env -i PATH=/nonexistent "$program" serve > "$work/peer.log" &
    fi
    server=$!
    attempts=0
    until [ -s "$work/peer.log" ]; do
        kill -0 "$server" 2>/dev/null || exit 1
        attempts=$((attempts + 1))
        if [ "$attempts" -gt 500 ]; then
            echo "Loopback $fixture peer did not start" >&2
            exit 1
        fi
        sleep 0.01
    done
    IFS= read -r port < "$work/peer.log"
    case "$port" in ''|*[!0-9]*) cat "$work/peer.log" >&2; exit 1;; esac
    run_rpc_fixture "$program" probe "$port"
    wait "$server"
    server=
    cat "$work/peer.log"
    unlink "$work/peer.log"
    if [ "$compiler" != --prebuilt ]; then unlink "$program"; fi
done
rmdir "$work"
