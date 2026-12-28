#!/bin/sh
# Talk to the language server the way an editor does.
set -eu
lsp=${1:-./bin/enoch-lsp}
case $lsp in /*) ;; *) lsp=$PWD/$lsp ;; esac
dir=$(mktemp -d build/.lsp.XXXXXX)
trap 'rm -rf "$dir"' EXIT
trap 'exit 1' HUP INT TERM
file="$PWD/$dir/app.en"
uri="file://$file"
printf 'best(v []ი)\n † λv>0\n § ∀(k,0,λv,v[k]<=●)\n{v[0]}\n►() § ●==0{0}\nlater(x) § ●==0 ξ\n' > "$file"
send() {
    n=$(printf '%s' "$1" | wc -c | tr -d ' ')
    printf 'Content-Length: %s\r\n\r\n%s' "$n" "$1"
}
doc='"textDocument":{"uri":"'$uri'"}'
text='best(v []ი)\n † λv>0\n § ∀(k,0,λv,v[k]<=●)\n{v[0]}\n►() § ●==0{0}\nlater(x) § ●==0 ξ\n'
{
    send '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"capabilities":{}}}'
    send '{"jsonrpc":"2.0","method":"initialized","params":{}}'
    send '{"jsonrpc":"2.0","method":"textDocument/didOpen","params":{"textDocument":{"uri":"'"$uri"'","text":"'"$text"'"}}}'
    send '{"jsonrpc":"2.0","id":2,"method":"textDocument/hover","params":{'"$doc"',"position":{"line":2,"character":3}}}'
    send '{"jsonrpc":"2.0","id":3,"method":"textDocument/definition","params":{'"$doc"',"position":{"line":0,"character":1}}}'
    send '{"jsonrpc":"2.0","id":4,"method":"textDocument/documentSymbol","params":{'"$doc"'}}'
    send '{"jsonrpc":"2.0","method":"textDocument/didChange","params":{'"$doc"',"contentChanges":[{"text":"f(x) post ●==x{x}\n pos"}]}}'
    send '{"jsonrpc":"2.0","id":5,"method":"textDocument/completion","params":{'"$doc"',"position":{"line":1,"character":4}}}'
    send '{"jsonrpc":"2.0","id":6,"method":"textDocument/codeAction","params":{'"$doc"',"range":{"start":{"line":0,"character":5},"end":{"line":0,"character":9}},"context":{"diagnostics":[]}}}'
    send '{"jsonrpc":"2.0","id":7,"method":"nonsense","params":{}}'
    send '{"jsonrpc":"2.0","id":8,"method":"shutdown"}'
    send '{"jsonrpc":"2.0","method":"exit"}'
} | "$lsp" > "$dir/out"
line() { grep -F -- "$1" "$dir/out" | grep -qF -- "$2" || { echo "expected $2 in the reply with $1" >&2; cat "$dir/out" >&2; exit 1; }; }
line '"id":1,' '"completionProvider"'
line 'publishDiagnostics' 'best: not proved: function postcondition'
line 'publishDiagnostics' 'fails when {\"v\":['
line 'publishDiagnostics' 'todo: later runs as a placeholder'
line '"id":2,' 'Whether a claim holds for every index in a range.'
line '"id":3,' '"start":{"line":0,"character":0}'
line '"id":4,' '"name":"later","detail":"todo"'
line 'publishDiagnostics' 'write § instead of post'
line '"id":5,' '"newText":"§"'
line '"id":6,' '"title":"Write §"'
line '"id":7,' '-32601'
line '"id":8,' '"result":null'
echo 'ok language server: diagnostics, counterexamples, hover, definition, symbols, completion and fixes'
