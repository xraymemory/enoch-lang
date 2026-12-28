#!/bin/sh
# Explicitly opt-in OS provider test. No public server or system trust
# installation is involved. All generated credentials live in this run.
set -eu
umask 077
ssl=$1
client=$2
dir=$(mktemp -d "$PWD/build/loopback-tls.XXXXXX")
peer=
clean_fixture() {
    if [ -n "$peer" ]; then
        kill -TERM "$peer" 2>/dev/null || :
        wait "$peer" 2>/dev/null || :
    fi
    for name in server.key server.crt server.log; do
        if [ -f "$dir/$name" ]; then unlink "$dir/$name"; fi
    done
    rmdir "$dir"
}
trap clean_fixture EXIT
trap 'exit 1' HUP INT TERM
"$ssl" req -x509 -newkey ed25519 -noenc -days 1 -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost -keyout "$dir/server.key" -out "$dir/server.crt"
"$ssl" s_server -accept 127.0.0.1:0 -cert "$dir/server.crt" -key "$dir/server.key" \
  -www -naccept 3 >"$dir/server.log" 2>&1 &
peer=$!
n=0
until grep -q '^ACCEPT ' "$dir/server.log"; do
    n=$((n+1))
    if [ "$n" -gt 200 ]; then cat "$dir/server.log"; exit 1; fi
    sleep 0.01
done
port=$(sed -n 's/^ACCEPT .*:\([0-9][0-9]*\).*$/\1/p' "$dir/server.log" | head -1)
if ! env -i PATH=/nonexistent "$client" "$ssl" "$dir/server.crt" "$port"; then
    cat "$dir/server.log"
    exit 1
fi
wait "$peer"
peer=
