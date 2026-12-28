#!/bin/sh
# Proofs about bits: the rules of Life for all 64 cells of any board. Each
# broken version must be refused, with a board that breaks it.
set -eu
cc=${1:-./bin/enochc}
quest=${2:-./bin/enoch-quest}
src=examples/life64.en
dir=$(mktemp -d build/.bits.XXXXXX)
trap 'rm -rf "$dir"' EXIT
trap 'exit 1' HUP INT TERM
check() { if cmp -s $src "$dir/$1.en"; then echo "the edit for $1 changed nothing" >&2; exit 1; fi; "$quest" check "$dir/$1.en" > "$dir/$1.out" 2>&1 && echo accepted >> "$dir/$1.out"; true; }
sed 's/c(g,k,63)/c(g,k,55)/' $src > "$dir/neighbor.en"
sed 's/)==3?/)==4?/' $src > "$dir/rule.en"
sed 's/F^G/F|G/;s/D^F)/D|F)/;s/^e←H^K/e←H|K/' $src > "$dir/adder.en"
sed 's/m×127/m×63/' $src > "$dir/edge.en"
"$cc" run $src > "$dir/ok.out" 2>&1 & first=$!
check neighbor & check rule & check adder & check edge &
wait $first || { cat "$dir/ok.out" >&2; exit 1; }
wait
test "$(grep -c . "$dir/ok.out")" = 40
for name in neighbor rule adder edge; do
    grep -qF '"kind":"counterexample","needs":"function postcondition"' "$dir/$name.out" && grep -qE '"when":\{"g":-?[0-9]+\}' "$dir/$name.out" || { echo "$name:" >&2; cat "$dir/$name.out" >&2; exit 1; }
done
echo 'ok proofs about bits: Life on all boards, and a breaking board for each of four broken rules'
