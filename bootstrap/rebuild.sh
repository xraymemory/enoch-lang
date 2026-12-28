#!/bin/sh
# File staging and publication only. tools/rebuild.en drives all three
# compilations, compares the images and exercises the resulting compiler.
set -eu
cd "$(dirname "$0")/.."
seed=${1:-./bin/enochc}
jobs=${2:-1}
case "$jobs" in
    1|2|3|4) ;;
    *) echo 'PROOF_JOBS must be an integer from 1 through 4.' >&2; exit 1 ;;
esac
if [ -z "${1:-}" ] && [ ! -x "$seed" ]; then
    case "$(uname -s)-$(uname -m)" in
        Darwin-arm64) arch=darwin-arm64 ;;
        Linux-x86_64) arch=linux-amd64 ;;
        Linux-aarch64|Linux-arm64) arch=linux-arm64 ;;
        *) echo 'No Enoch seed for this host. Set SEED=/path/to/enochc.' >&2; exit 1 ;;
    esac
    seed=bootstrap/seeds/enochc-$arch
    if command -v sha256sum >/dev/null; then sha256sum -c "$seed.sha256"
    else shasum -a 256 -c "$seed.sha256"; fi
fi
if [ ! -x "$seed" ]; then
    echo "Missing Enoch compiler: $seed. Set SEED=/path/to/enochc." >&2
    exit 1
fi
mkdir -p build/bootstrap bin
work=$(mktemp -d build/bootstrap/.run.XXXXXX)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$work/src"
cp bootstrap/*.en "$work/src/"

# No host language, assembler, linker, package manager, or PATH lookup.
# The separate SMT solver is invoked by its absolute path.
env -i PATH=/nonexistent "$seed" build tools/rebuild.en -o "$work/rebuild"
env -i PATH=/nonexistent "$work/rebuild" "$seed" "$work" "$jobs"
if [ "$(uname -s)" = Darwin ] && command -v codesign >/dev/null; then
    codesign --verify --strict "$work/stage3"
fi
for src in bootstrap/*.en; do cmp "$src" "$work/src/${src##*/}"; done
for src in "$work"/src/*.en; do cmp "$src" "bootstrap/${src##*/}"; done

# Leave the installed compiler untouched on failure. Retain all three stages,
# the Enoch controller and the last stage's full proof request.
cp "$work/stage3" "$work/enochc"
chmod 755 "$work/enochc"
for file in stage1 stage2 stage3 compiler.smt2 machine.smt2 machine.txt ownership.smt2 ownership.txt isa.smt2 isa.txt rebuild; do mv -f "$work/$file" "build/bootstrap/$file"; done
mv -f "$work/enochc" bin/enochc
printf 'Installed bin/enochc.\n'
if command -v sha256sum >/dev/null; then sha256sum bin/enochc
elif command -v shasum >/dev/null; then shasum -a 256 bin/enochc
fi
