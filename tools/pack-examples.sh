#!/bin/sh
# Rewrite the examples in their cheapest glyph-only spelling, or with --check
# only report the ones that would change. The tool compares canonical tokens
# before it writes, so the programs stay the same. alchemy.en and spells.ens
# demonstrate the other alphabet and are left alone.
set -eu
if [ "${1:-}" = --one ]; then
    # Internal: --one MODE WORK FILE
    new="$3/$(printf %s "$4" | tr / _)"
    log=$(bin/enoch-tokens pack "${O200K:-o200k_base}" "$4" -o "$new") ||
        { echo "$4: $log" >&2; exit 1; }
    cmp -s "$4" "$new" && exit 0
    echo "$4: $log" | tee "$new.changed"
    # Write through the existing file to keep its mode.
    [ "$2" = check ] || cat "$new" > "$4"
    exit 0
fi
cd "$(dirname "$0")/.."
mode=write
[ "${1:-}" = --check ] && mode=check
mkdir -p build
work=$(mktemp -d build/.pack.XXXXXX)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
find examples -type f \( -name '*.en' -o -name '*.ens' -o -name '*.bad' -o -name '*.reject' \) |
    grep -v -e '^examples/alchemy\.en$' -e '^examples/spells\.ens$' | sort > "$work/list"
xargs -P 4 -n 1 sh tools/pack-examples.sh --one "$mode" "$work" < "$work/list"
changed=$(find "$work" -name '*.changed' | wc -l | tr -d ' ')
if [ "$mode" = check ] && [ "$changed" -gt 0 ]; then
    echo "$changed examples are not packed. Run make pack." >&2
    exit 1
fi
echo "ok $(wc -l < "$work/list" | tr -d ' ') examples, $changed changed"
