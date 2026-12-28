#!/bin/sh
# Process orchestration only. All state, decoding and recovery assertions
# are performed in the native Enoch test programs.
set -eu
umask 077
compiler=${1:-./bin/enochc}
parent=${2:-./build}
runner=${3:-}
mkdir -p "$parent"
work=$(mktemp -d "$parent/enoch-db.XXXXXX")
programs=$work
writer1=
writer2=
paused=
cleanup_db_processes() {
    for pid in "$writer1" "$writer2" "$paused"; do
        if [ -n "$pid" ]; then
            kill -TERM "$pid" 2>/dev/null || :
            wait "$pid" 2>/dev/null || :
        fi
    done
    if [ -d "$work" ]; then
        printf 'Database test evidence retained in %s\n' "$work" >&2
    fi
}
trap cleanup_db_processes EXIT
trap 'exit 1' HUP INT TERM

if [ "$compiler" = --prebuilt ]; then
    programs=$parent
else
    for name in platform-db platform-db-format platform-db-bulk platform-db-race platform-db-recovery; do
        "$compiler" build "tests/$name.en" --keep-all -o "$programs/$name"
    done
fi

run_native_db() {
    if [ -n "$runner" ]; then
        env -i PATH=/nonexistent "$runner" "$@"
    else
        env -i PATH=/nonexistent "$@"
    fi
}

# In a background subshell, replace the shell itself, so the saved PID is
# the paused executable or the optional target runner.
launch_native_db() {
    if [ -n "$runner" ]; then
        exec env -i PATH=/nonexistent "$runner" "$@"
    else
        exec env -i PATH=/nonexistent "$@"
    fi
}

run_native_db "$programs/platform-db" "$work/store"
run_native_db "$programs/platform-db-format"
run_native_db "$programs/platform-db-bulk"
run_native_db "$programs/platform-db-race" "$work/race" init
launch_native_db "$programs/platform-db-race" "$work/race" writer-one &
writer1=$!
launch_native_db "$programs/platform-db-race" "$work/race" writer-two &
writer2=$!
wait "$writer1"
writer1=
wait "$writer2"
writer2=
run_native_db "$programs/platform-db-race" "$work/race" check

run_native_db "$programs/platform-db-recovery" "$work/recovery" init
for boundary in stage rename; do
    launch_native_db "$programs/platform-db-recovery" "$work/recovery" "$boundary" &
    paused=$!
    attempts=0
    until [ -s "$work/recovery/paused" ]; do
        kill -0 "$paused" 2>/dev/null || exit 1
        attempts=$((attempts + 1))
        if [ "$attempts" -gt 1000 ]; then
            echo 'Recovery worker did not reach its checkpoint' >&2
            exit 1
        fi
        sleep 0.01
    done
    kill -KILL "$paused"
    wait "$paused" 2>/dev/null || :
    paused=
    run_native_db "$programs/platform-db-recovery" "$work/recovery" "recover-$boundary"
done

if [ "$programs" = "$work" ]; then
    for name in platform-db platform-db-format platform-db-bulk platform-db-race platform-db-recovery; do
        unlink "$work/$name"
    done
fi
rmdir "$work"
