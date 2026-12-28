#!/bin/sh
# Start only the fixed Enoch loopback fixture. The parser and all protocol
# assertions run in the Enoch executables without a runtime search path.
set -eu
umask 077
compiler=${1:-./bin/enochc}
parent=${2:-./build}
runner=${3:-}
mkdir -p "$parent"
work=$(mktemp -d "$parent/enoch-mail.XXXXXX")
programs=$work
server=
stop_mail_fixture() {
    if [ -n "$server" ]; then
        kill -TERM "$server" 2>/dev/null || :
        wait "$server" 2>/dev/null || :
    fi
    if [ -d "$work" ]; then
        printf 'Mail test evidence retained in %s\n' "$work" >&2
    fi
}
trap stop_mail_fixture EXIT
trap 'exit 1' HUP INT TERM

if [ "$compiler" = --prebuilt ]; then
    programs=$parent
else
    "$compiler" coverage tests/platform-mail-protocols.en
    for name in platform-mail platform-mail-peer; do
        "$compiler" build "tests/$name.en" --keep-all -o "$programs/$name"
    done
fi

run_mail_fixture() {
    if [ -n "$runner" ]; then
        env -i PATH=/nonexistent "$runner" "$@"
    else
        env -i PATH=/nonexistent "$@"
    fi
}

run_mail_fixture "$programs/platform-mail"
if [ -n "$runner" ]; then
    env -i PATH=/nonexistent "$runner" "$programs/platform-mail-peer" serve > "$work/peer.log" &
else
    env -i PATH=/nonexistent "$programs/platform-mail-peer" serve > "$work/peer.log" &
fi
server=$!
attempts=0
until [ -s "$work/peer.log" ]; do
    kill -0 "$server" 2>/dev/null || exit 1
    attempts=$((attempts + 1))
    if [ "$attempts" -gt 500 ]; then
        echo 'Loopback mail peer did not start' >&2
        exit 1
    fi
    sleep 0.01
done
IFS= read -r port < "$work/peer.log"
case "$port" in ''|*[!0-9]*) cat "$work/peer.log" >&2; exit 1;; esac
run_mail_fixture "$programs/platform-mail-peer" probe "$port"
wait "$server"
server=
unlink "$work/peer.log"
if [ "$programs" = "$work" ]; then
    unlink "$work/platform-mail"
    unlink "$work/platform-mail-peer"
fi
rmdir "$work"
