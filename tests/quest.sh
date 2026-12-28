#!/bin/sh
# Drive the agent workflow end to end with the compiler and quest tool given.
set -eu
cc=${1:-./bin/enochc}
quest=${2:-./bin/enoch-quest}
plan=examples/quests/plan.en
body=examples/quests/bodies
dir=$(mktemp -d build/.quest.XXXXXX)
trap 'rm -rf "$dir"' EXIT
trap 'exit 1' HUP INT TERM
has() { printf '%s\n' "$1" | grep -qF -- "$2" || { echo "expected $2 in: $1" >&2; exit 1; }; }
refuse() { if out=$("$@" 2>&1); then echo "accepted: $*" >&2; exit 1; fi; }

test "$("$quest" list $plan | wc -l | tr -d ' ')" = 3
has "$("$quest" check $plan)" '"open":["clamp","clean","best"]'

# No compiler command accepts an open quest.
for action in build verify check test run smt attest inspect interpret coverage expand certificate; do
    case $action in
        build) refuse "$cc" build $plan -o "$dir/app" ;;
        attest) refuse "$cc" attest $plan --image "$cc" ;;
        *) refuse "$cc" $action $plan ;;
    esac
    has "$out" 'open quest clamp'
done
test ! -e "$dir/app"

# A brief is a program that can be checked and filled by itself.
"$quest" brief $plan best > "$dir/brief.en"
"$quest" fill "$dir/brief.en" best=$body/best.body -o "$dir/brief-done.en" > "$dir/log"
if "$quest" brief $plan missing > "$dir/log"; then exit 1; fi

# Fill in either order, then all at once. The results are identical.
"$quest" fill $plan best=$body/best.body -o "$dir/a.en" > "$dir/log"
"$quest" fill "$dir/a.en" clamp=$body/clamp.body clean=$body/clean.body -o "$dir/b.en" > "$dir/log"
"$quest" fill $plan clean=$body/clean.body clamp=$body/clamp.body best=$body/best.body -o "$dir/c.en" > "$dir/log"
has "$(cat "$dir/log")" '"open":[]'
cmp "$dir/b.en" "$dir/c.en"
"$cc" build "$dir/c.en" --require-equivalence -o "$dir/app"
test "$("$dir/app")" = 100

# Reject a false body, an injected declaration, a duplicate and an overwrite.
printf '{v[0]}\n' > "$dir/false.body"
refuse "$quest" fill $plan best="$dir/false.body" -o "$dir/no.en"
has "$out" '"kind":"counterexample"'
printf '{if x>0{return 1}0}\n' > "$dir/letters.body"
refuse "$quest" fill $plan clamp="$dir/letters.body" -o "$dir/no.en"
has "$out" 'clamp: write △ instead of if'
for text in '{x} ☆ extra()β{■}' '{x}}' 'x' '{x'; do
    printf '%s\n' "$text" > "$dir/bad.body"
    refuse "$quest" fill $plan clamp="$dir/bad.body" -o "$dir/no.en"
    has "$out" 'expected exactly one'
done
refuse "$quest" fill $plan best=$body/best.body best=$body/best.body -o "$dir/no.en"
refuse "$quest" fill $plan best=$body/best.body -o "$dir/a.en"
test ! -e "$dir/no.en"

# A caller that asks for more than a contract promises fails before any body exists.
sed 's/top<=100/top<=99/' $plan > "$dir/greedy.en"
refuse "$quest" check "$dir/greedy.en"
has "$out" '"function":"main"'

# Bodies may change freely. Contracts and specs may not.
has "$("$quest" pact $plan "$dir/c.en")" kept
sed 's/●<=100/●<=200/' $plan > "$dir/weaker.en"
refuse "$quest" pact $plan "$dir/weaker.en"
has "$out" '"changed"'

# Quests of every kind, one of them in an imported file, in one program.
work="$dir/work"
cp -R tests/quests "$work"
app="$work/app.en"
b="$work/bodies"
has "$("$quest" list "$app")" '"file":"'"$work"'/lib/stats.en"'
has "$("$quest" check "$app")" '"open":["biggest","sumsq","pick","upto","send","weak","picks"]'
refuse "$cc" build "$app" -o "$dir/app2"
cp "$app" "$dir/original.en"

# A failed proof comes with inputs that break the claim.
printf '{t←v[0]\nt}\n' > "$dir/liar.body"
refuse "$quest" fill "$app" biggest="$dir/liar.body" -o "$dir/no.en"
has "$out" '"when":{"v":['

# Terms: a size limit and a list of allowed effects.
printf '{★x;0}\n' > "$dir/print.body"
refuse "$quest" fill "$app" send="$dir/print.body" -o "$dir/no.en"
has "$out" 'send: it may not use print'
printf '{r←ხ("127.0.0.1",1,"x",1);r.ok?1:0}\n' > "$dir/net.body"
"$quest" fill "$app" send="$dir/net.body" -o "$dir/net.en" > "$dir/log"
awk 'NR==1 { sub(/[{]/, "{extra←v[0]\nextra←extra\nextra←extra\nextra←extra\nextra←extra\n") } { print }' $b/biggest.body > "$dir/long.body"
refuse "$quest" fill "$app" biggest="$dir/long.body" -o "$dir/no.en"
has "$out" 'the budget is 80'

# Lazy bodies fool a weak contract and not a strong one.
refuse "$quest" trick "$app" weak
has "$out" '"fooled_by":["{0}"'
has "$("$quest" trick "$app" biggest)" '"fooled_by":[]'

# Claims are exclusive, and next hands out the most needed quest first.
has "$("$quest" next "$app" alice)" '"quest":"biggest"'
refuse "$quest" claim "$app" biggest bob
has "$out" 'already claimed by alice'
refuse "$quest" fill "$app" biggest=$b/biggest.body --in-place --by bob
refuse "$quest" release "$app" biggest bob

# Fill in place across files, with signed receipts.
"$quest" key "$dir/key" > "$dir/public"
key=$(sed 's/.*"key":"\([0-9a-f]*\)".*/\1/' "$dir/public")
log="$dir/ledger.jsonl"
"$quest" fill "$app" biggest=$b/biggest.body --in-place --by alice --ledger "$log" --key "$dir/key" > "$dir/out"
test ! -e "$app.biggest.claim"
"$quest" fill "$app" sumsq=$b/sumsq.body pick=$b/pick.body upto=$b/upto.body --in-place --by bob --ledger "$log" --key "$dir/key" > "$dir/out"
"$quest" fill "$app" send=$b/send.body weak=$b/weak.body picks=$b/picks.body --in-place --by carol --ledger "$log" --key "$dir/key" > "$dir/out"
has "$(cat "$dir/out")" '"open":[]'
has "$("$quest" audit "$log" "$app" "$key")" '"receipts":7,"stale":[]'
test "$("$cc" run "$app" | tr '\n' ' ')" = '9 0 1 2 '
cp "$dir/original.en" "$work/original.en"
has "$("$quest" pact "$work/original.en" "$app")" kept
sed 's/"agent":"bob"/"agent":"eve"/' "$log" > "$dir/forged"
refuse "$quest" audit "$dir/forged"
sed 1d "$log" > "$dir/cut"
refuse "$quest" audit "$dir/cut"
has "$out" 'broken chain'
cp "$app" "$dir/app.txt"
sed 's/{which?x:y}/{which?(x):y}/' "$dir/app.txt" > "$app"
if cmp -s "$dir/app.txt" "$app"; then exit 1; fi
refuse "$quest" audit "$log" "$app"
has "$out" '"stale":["pick"]'

# A todo runs as an honest placeholder and can be filled like a quest.
todo=tests/quests/todo.en
"$cc" build $todo -o "$dir/todo" 2> "$dir/notes"
has "$(cat "$dir/notes")" 'todo sendEmail'
test "$("$dir/todo" | tr '\n' ' ')" = '0 0 false not built yet 3 '
has "$("$quest" check $todo)" '"open":[],"todo":["sendEmail","loadThemes","premium","receipt","retries","receipts"]'
printf '{1}\n' > "$dir/one.body"
"$quest" fill $todo sendEmail="$dir/one.body" -o "$dir/todo2.en" > "$dir/log"
test "$("$cc" run "$dir/todo2.en" 2>/dev/null | head -1)" = 1
printf 'price(x)§●>0 ξ\n►()§●==0{0}\n' > "$dir/dishonest.en"
refuse "$cc" build "$dir/dishonest.en" -o "$dir/no"
has "$out" 'unproved'

# English is not a spelling of Enoch.
printf 'main()post result==0{0}\n' > "$dir/english.en"
refuse "$cc" check "$dir/english.en"
has "$out" 'write ► instead of main'

# Overflow, partial proofs and reopening a finished function.
printf 'mid(lo,hi)† lo<=hi §●==(lo+hi)/2{(lo+hi)/2}\nsafe(x)†0<=x&&x<100 §●==x×2{x×2}\n►()§●==0{0}\n' > "$dir/old.en"
refuse "$quest" wraps "$dir/old.en"
has "$out" '"function":"mid","operator":"+"'
if printf '%s' "$out" | grep -q safe; then exit 1; fi
sed 's/{x×2}/{x+x}/' "$dir/old.en" > "$dir/new.en"
has "$("$quest" check "$dir/new.en" --since "$dir/old.en")" '"rechecked":["safe"]'
sed 's/{x×2}/{x+1}/' "$dir/old.en" > "$dir/wrong.en"
refuse "$quest" check "$dir/wrong.en" --since "$dir/old.en"
"$quest" reopen "$dir/old.en" safe -o "$dir/open.en" --save "$dir/safe.body" > "$dir/log"
has "$("$quest" list "$dir/open.en")" '"quest":"safe"'
"$quest" fill "$dir/open.en" safe="$dir/safe.body" -o "$dir/closed.en" > "$dir/log"
has "$("$quest" pact "$dir/old.en" "$dir/closed.en")" kept

# One hub, several machines. Here each machine is a directory.
hub=${3:-./bin/enoch-hub}
"$hub" key "$dir/team" > "$dir/log"
"$hub" key "$dir/other" > "$dir/log"
start() {
    # A log from the previous run must not look like a server that is ready.
    rm -f "$dir/hub.log"; : > "$dir/hub.log"
    "$hub" serve "$dir/team" "$dir/state" 127.0.0.1 "$1" > "$dir/hub.log" 2>&1 &
    pid=$!
    trap 'kill $pid 2>/dev/null || true; rm -rf "$dir"' EXIT
    for try in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do grep -q listening "$dir/hub.log" && break; sleep 0.2; done
    grep -q listening "$dir/hub.log" || { echo 'the hub did not start' >&2; exit 1; }
    port=$(sed -n 's/.*:\([0-9]*\)$/\1/p' "$dir/hub.log")
    net="--hub 127.0.0.1:$port --team $dir/team"
}
start 0
for a in a1 a2 a3 a4 a5 a6; do
    ("$quest" claim $plan best $a $net > "$dir/race.$a" || true) &
    racers="${racers:-} $!"
done
wait $racers
test "$(cat "$dir"/race.* | grep -c '"ok":true')" = 1
winner=$("$quest" board $plan $net | sed -n 's/.*"best","claimed":"\([a-z0-9]*\)".*/\1/p')
refuse "$quest" board $plan --hub "127.0.0.1:$port" --team "$dir/other"
refuse "$quest" release $plan best nobody $net
"$quest" offer $plan best=$body/best.body "$winner" $net > "$dir/log"
refuse "$quest" offer $plan clean="$dir/false.body" bob $net
# Claims and answers survive a restart.
kill $pid; wait $pid 2>/dev/null || true
start 0
has "$("$quest" board $plan $net)" '"answers":["'"$winner"'"]'
has "$("$quest" next $plan bob $net)" '"ok":true'
has "$("$quest" next $plan bob $net)" '"ok":true'
refuse "$quest" next $plan carol $net
"$quest" offer $plan clean=$body/clean.body bob $net > "$dir/log"
"$quest" offer $plan clamp=$body/clamp.body bob $net > "$dir/log"
"$quest" gather $plan $net -o "$dir/gathered.en" --ledger "$dir/hub.jsonl" > "$dir/log"
has "$(cat "$dir/log")" '"open":[]'
cmp "$dir/gathered.en" "$dir/c.en"
has "$("$quest" board $plan $net)" '"claimed":null,"answers":[]'
kill $pid; wait $pid 2>/dev/null || true

# The same tools over the Model Context Protocol.
mcp=${4:-./bin/enoch-mcp}
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}' \
    '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
    '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
    '{"jsonrpc":"2.0","id":"x","method":"tools/call","params":{"name":"enoch_check","arguments":{"file":"'$plan'"}}}' \
    '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"quest_brief","arguments":{"file":"'$plan'","quest":"--help"}}}' \
    '{"jsonrpc":"2.0","id":5,"method":"nonsense"}' 'garbage' | "$mcp" > "$dir/mcp"
test "$(wc -l < "$dir/mcp" | tr -d ' ')" = 6
has "$(sed -n 1p "$dir/mcp")" '"protocolVersion":"2025-06-18"'
has "$(sed -n 2p "$dir/mcp")" '"name":"quest_brief"'
has "$(sed -n 3p "$dir/mcp")" '\"open\":[\"clamp\",\"clean\",\"best\"]'
has "$(sed -n 4p "$dir/mcp")" '"isError":true'
has "$(sed -n 5p "$dir/mcp")" '-32601'
has "$(sed -n 6p "$dir/mcp")" '-32700'
echo 'ok quests: every kind and file, counterexamples, terms, tricks, receipts, todos, overflow, partial proofs, a shared hub and MCP'
