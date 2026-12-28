#!/bin/sh
# Start two verified programs. The Enoch controller measures builds and
# checks complete output bytes. A sibling observes their process tree.
set -eu
d=$1
cc=$2
pairs=$3
ps_bin=$(command -v ps)
folder=$(mktemp -d "$d/results.XXXXXX")
echo "$folder"
printf '0' > "$folder/current"
shift 3
env -i PATH=/nonexistent "$d/run" "$cc" "$folder" "$pairs" "$@" > "$folder/builds.tsv" &
controller=$!
status=0
env -i PATH=/nonexistent "$d/watch" "$controller" "$folder/current" "$ps_bin" > "$folder/rss.tsv" || status=$?
wait "$controller" || exit 1
test "$status" -eq 0 || exit "$status"
cat "$folder/builds.tsv"
env -i PATH=/nonexistent "$d/report" "$folder" > "$folder/summary.tsv"
cat "$folder/summary.tsv"
