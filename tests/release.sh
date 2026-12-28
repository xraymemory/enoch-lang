#!/bin/sh
# Stage two different source histories and use external readers only to
# confirm the native writer's format and checksums. No caller files change.
set -eu
export LC_ALL=C
dir=$(mktemp -d build/.release-tests.XXXXXX)
trap 'rm -rf "$dir"' EXIT
trap 'exit 1' HUP INT TERM
pack=$PWD/bin/enoch-release
seed=$PWD/bootstrap/seeds
stage="$dir/src"
mkdir -p "$stage/bootstrap/seeds" "$stage"/std "$stage"/tools "$stage"/examples \
    "$stage"/tests "$stage"/docs "$stage"/bench "$stage"/plugins "$stage"/packaging "$stage"/editors "$stage"/build/release/evidence
cp "$seed"/enochc-* "$stage/bootstrap/seeds"
printf 'test\n' > "$stage/README.md"
printf 'MIT License\n' > "$stage/LICENSE"
cp enoch.png "$stage/enoch.png"
printf 'all:\n' > "$stage/Makefile"
printf 'fixture\n' > "$stage/examples/hello.en"
printf 'not a release file\n' > "$stage/tools/unused.py"
printf '#!/bin/sh\n' > "$stage/bootstrap/rebuild.sh"
printf 'checked\n' > "$stage/build/release/evidence/replay.log"
(
    cd "$stage"
    env -i PATH=/nonexistent "$pack" ../one.tar.bz2
    # Neither metadata nor order of creation is an archive input.
    mv README.md README.save
    cp README.save README.md
    chmod 600 README.md
    env -i PATH=/nonexistent "$pack" ../two.tar.bz2
    cmp ../one.tar.bz2 ../two.tar.bz2
    env -i PATH=/nonexistent "$pack" ../one.tar.gz
    env -i PATH=/nonexistent "$pack" ../proof.tar.gz --evidence
    if env -i PATH=/nonexistent "$pack" ../invalid.zip; then exit 1; fi
    test ! -e ../invalid.zip
    ln -s hello.en examples/alias.en
    if env -i PATH=/nonexistent "$pack" ../two.tar.bz2; then exit 1; fi
    unlink examples/alias.en
    printf 'bad checksum\n' > bootstrap/seeds/enochc-linux-amd64.sha256
    if env -i PATH=/nonexistent "$pack" ../two.tar.bz2; then exit 1; fi
    cmp ../one.tar.bz2 ../two.tar.bz2
)
(
    cd "$dir"
    gzip -dc one.tar.gz > from-gzip.tar
    bzip2 -dc one.tar.bz2 > from-bzip2.tar
    cmp from-gzip.tar from-bzip2.tar
    tar -xf from-bzip2.tar
    tar -xzf proof.tar.gz
    test -f enoch-0.6-evidence/replay.log
    test ! -e enoch-0.6-native/tools/unused.py
    test ! -e enoch-0.6-native/build
    test -f enoch-0.6-native/LICENSE
    test -x enoch-0.6-native/bootstrap/rebuild.sh
    test -x enoch-0.6-native/bootstrap/seeds/enochc-linux-amd64
    for name in enoch-0.6-native enoch-0.6-evidence; do
        (cd "$name"
         if command -v sha256sum >/dev/null; then sha256sum -c SHA256SUMS
         else shasum -a 256 -c SHA256SUMS; fi)
    done
)
echo 'ok reproducible packages, checksums, modes, evidence separation and refusal without replacement'
