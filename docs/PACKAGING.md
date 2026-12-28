# Building and checking a release

Run these commands from an immutable checkout after the [bootstrap and release checks](BOOTSTRAP.md) have passed. Packages contain source and the three checked bootstrap seeds. Executables in `bin/` and local build directories stay outside the package.

~~~sh
make test-release
make release
make release PACKAGE=build/release/enoch-0.6-native.tar.gz
~~~

The default output is `build/release/enoch-0.6-native.tar.bz2`. Both formats contain identical TAR bytes for the same input tree. The [packager](../tools/release.en) runs as a native Enoch executable with an empty tool search path. Enoch supplies directory traversal, lexical sorting, file checksums, TAR records, compression and inverse validation. The [test harness](../tests/release.sh) also checks the bytes with independent Unix tools. Those tools are optional for writing the archive.

## Opening the archive

Obtain the archive checksum through a trusted channel and compare it with the checksum printed at creation. Extract into an empty directory.

~~~sh
tar -xjf enoch-0.6-native.tar.bz2
cd enoch-0.6-native
shasum -a 256 -c SHA256SUMS
make rebootstrap
make replay
bin/enoch run examples/hello.en
~~~

On Linux, `sha256sum -c SHA256SUMS` is equivalent. The distributed compiler seeds are native binaries for macOS ARM64, Linux ARM64 and Linux x86-64. Building programs requires Z3. The checksum manifest detects damaged files. A trusted distribution channel is still needed for authenticity.

## Input and publication rules

The tool walks `bootstrap/`, `std/`, `tools/`, `examples/`, `tests/`, `docs/`, `bench/` and `plugins/`. It adds the top-level README and Makefile. It admits a fixed list of source, documentation, test, benchmark and data suffixes plus the three seed paths. Rust files are comparison subjects. The historical Go toolchain and Python drivers are omitted. Input file names must be portable relative paths. Links and special files cause failure.

The tool compares all three checked-in seed checksum rows with the actual bytes it packages. It writes a SHA-256 row for each payload in byte-lexical path order. TAR headers have timestamp, UID and GID zero. Files receive mode 0644, seeds and shell scripts 0755. Filesystem metadata and enumeration order cannot alter successful output. The maximum uncompressed TAR size is 32 MiB. The BZip2 writer uses 32 KiB blocks.

Before publication, the reader checks every member's path and content, and the corresponding compression decoder checks its output against the raw archive. Failure before the final atomic save leaves an existing output unchanged. The packager checks file shape and size but does not lock a changing checkout. Use a frozen source tree and review its contents before distributing.

To package separate evidence, stage selected summaries, logs, witnesses or proof terms under `build/release/evidence/` and run the following command.

~~~sh
bin/enoch-release build/release/enoch-0.6-evidence.tar.bz2 --evidence
~~~

This mode uses a separate member list and manifest. A build report, a witness and a proof are different artifacts. Use the [evidence reader](EVIDENCE.md) on the matching source and executable to check a witness.
