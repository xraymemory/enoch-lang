.PHONY: all bootstrap rebootstrap verify test bootstrap-test mutation-test coverage ports bench versus clean \
        tools test-extended test-memory test-backend test-live test-platform test-provider test-strict compiler-coverage web-bench replay \
        coverage-record coverage-check test-tokens ports-native test-evidence evidence-tools evidence-coverage library-index test-bzip2-interop \
        release test-release compiler-bench test-benchmarks-game macos-package pack check-pack test-quest test-lsp test-vscode vscode-package test-bits

# Builds start from the installed Enoch compiler or the platform's Enoch
# release seed on a fresh checkout. No host compiler is used for Enoch.
SEED ?=
PROOF_JOBS ?= 1
COMPILE_PAIRS ?= 2
ENOCH = ./bin/enochc
NATIVE_ARCH ?= host
RUSTC ?= rustc
OPENSSL ?= $(shell command -v openssl)
BZIP2 ?= $(shell command -v bzip2)
O200K ?= o200k_base
CL100K ?= cl100k_base
PACKAGE ?= build/release/enoch-0.6-native.tar.bz2
SOURCES = $(wildcard bootstrap/*.en) tools/rebuild.en bootstrap/rebuild.sh examples/hello.en

all: bin/enochc tools evidence-tools

tools: bin/enoch bin/enochscript bin/enoch-live bin/enoch-live-web bin/enoch-proof bin/enoch-replay bin/enoch-tokens bin/enoch-doc bin/enoch-quest bin/enoch-hub bin/enoch-mcp bin/enoch-lsp

bin/enoch-release: bin/enochc tools/release.en $(wildcard std/platform/*.en std/py/*.en) std/result.en
	env -i PATH=/nonexistent $(ENOCH) build tools/release.en --require-equivalence -o $@

release: bin/enoch-release
	mkdir -p build/release
	env -i PATH=/nonexistent bin/enoch-release "$(PACKAGE)"

test-release: bin/enoch-release
	sh tests/release.sh

# Generate fresh local artifacts. Publication is a separate, explicit step.
macos-package: all
	mkdir -p build/macos/Formula
	$(ENOCH) build tools/macos.en --require-equivalence -o build/macos/pack
	$(ENOCH) build tools/homebrew.en --require-equivalence -o build/macos/tap
	build/macos/pack brew build/macos/enoch-homebrew.tar.bz2
	build/macos/pack portable build/macos/enoch-portable.tar.bz2 "$$(brew --prefix z3)/bin/z3" "$$(brew --prefix z3)/LICENSE.txt"
	build/macos/tap "$(CURDIR)/build/macos/enoch-homebrew.tar.bz2" build/macos/Formula/enoch.rb

compiler-bench: bin/enochc
	mkdir -p build/compile
	$(ENOCH) build bench/compile/run.en -o build/compile/run
	$(ENOCH) build bench/compile/watch.en -o build/compile/watch
	$(ENOCH) build bench/compile/report.en -o build/compile/report
	sh bench/compile/collect.sh build/compile $(ENOCH) "$(COMPILE_PAIRS)"

test-benchmarks-game: all
	mkdir -p build/benchmarks-game
	env -i PATH=/nonexistent $(ENOCH) build tests/benchmarks.en -o build/benchmarks-game/check
	env -i PATH=/nonexistent build/benchmarks-game/check $(ENOCH) build/benchmarks-game

bin/enoch-doc: bin/enochc tools/doc.en tools/docindex.en $(wildcard std/platform/fs*.en) std/platform/inspect.en std/platform/lines.en std/py/json.en std/py/utf8.en std/py/pathgo.en std/result.en
	env -i PATH=/nonexistent $(ENOCH) build tools/doc.en -o $@

bin/enoch-quest: bin/enochc $(wildcard tools/quest*.en tools/hubwire.en bootstrap/*.en std/platform/*.en) std/result.en
	env -i PATH=/nonexistent $(ENOCH) build tools/quest.en -o $@

bin/enoch-hub: bin/enochc $(wildcard tools/hub*.en tools/quest*.en bootstrap/*.en std/platform/*.en) std/result.en
	env -i PATH=/nonexistent $(ENOCH) build tools/hub.en -o $@

bin/enoch-mcp: bin/enochc tools/mcp.en tools/wiretext.en std/py/json.en std/platform/process.en std/platform/io.en std/result.en
	env -i PATH=/nonexistent $(ENOCH) build tools/mcp.en -o $@

bin/enoch-lsp: bin/enochc $(wildcard tools/lsp*.en tools/quest*.en bootstrap/*.en) tools/wiretext.en std/platform/io.en std/result.en
	env -i PATH=/nonexistent $(ENOCH) build tools/lsp.en -o $@

test-lsp: all
	sh tests/lsp.sh bin/enoch-lsp

# Needs Node.js. The editor itself is replaced by a stand-in.
test-vscode: all
	node tests/vscode.js bin

vscode-package: bin/enochc
	mkdir -p build
	$(ENOCH) run tools/vsix.en build/enoch.vsix

test-bits: all
	sh tests/bits.sh $(ENOCH) bin/enoch-quest

test-quest: all
	sh tests/quest.sh $(ENOCH) bin/enoch-quest

library-index: bin/enoch-doc
	mkdir -p build/library
	env -i PATH=/nonexistent bin/enoch-doc --all > build/library/index.tsv
	env -i PATH=/nonexistent bin/enoch-doc --all --json > build/library/index.json

evidence-tools: bin/enoch-witness bin/enoch-audit bin/enoch-closed

bin/enoch-witness: bin/enochc tools/witness.en $(SOURCES)
	env -i PATH=/nonexistent $(ENOCH) build tools/witness.en -o $@

bin/enoch-audit: bin/enochc tools/audit.en $(SOURCES)
	env -i PATH=/nonexistent $(ENOCH) build tools/audit.en -o $@

bin/enoch-closed: bin/enochc $(wildcard tools/closed*.en) $(SOURCES)
	env -i PATH=/nonexistent $(ENOCH) build tools/closed.en -o $@

test-evidence: all evidence-tools
	mkdir -p build/proof-check/evidence
	$(ENOCH) build tests/evidence.en -o build/proof-check/evidence/tests
	env -i PATH=/nonexistent build/proof-check/evidence/tests $(ENOCH) bin/enoch-witness bin/enoch-audit build/proof-check/evidence bin/enoch-proof
	$(ENOCH) build tests/native-terms.en -o build/proof-check/evidence/leaves
	env -i PATH=/nonexistent build/proof-check/evidence/leaves $(ENOCH) bin/enoch-witness bin/enoch-proof build/proof-check/evidence
	$(ENOCH) build tests/closed-image.en -o build/proof-check/evidence/entry
	env -i PATH=/nonexistent build/proof-check/evidence/entry $(ENOCH) bin/enoch-witness bin/enoch-closed build/proof-check/evidence

bootstrap rebootstrap:
	sh bootstrap/rebuild.sh "$(SEED)" "$(PROOF_JOBS)"
	$(MAKE) tools

bin/enochc: $(SOURCES)
	sh bootstrap/rebuild.sh "$(SEED)" "$(PROOF_JOBS)"

bin/enoch bin/enochscript: bin/enochc
	ln -sf enochc $@

bin/enoch-live: bin/enochc tools/live.en std/liveabi.en std/livestep.en
	env -i PATH=/nonexistent $(ENOCH) build tools/live.en -o $@

bin/enoch-live-web: bin/enochc tools/live-web.en std/liveabi.en std/livestep.en std/livepage.en std/liveweb.en std/http.en
	env -i PATH=/nonexistent $(ENOCH) build tools/live-web.en -o $@

bin/enoch-proof: bin/enochc $(wildcard tools/proof*.en std/proof*.en bootstrap/*.en)
	env -i PATH=/nonexistent $(ENOCH) build tools/proof.en -o $@

bin/enoch-replay: bin/enochc tools/replay.en std/platform/fsbase.en std/result.en
	env -i PATH=/nonexistent $(ENOCH) build tools/replay.en -o $@

bin/enoch-tokens: bin/enochc $(wildcard tools/token*.en) std/py/base64.en std/py/utf8.en \
        std/platform/unicodeclasses.en std/platform/unicodeclassesdata.en $(wildcard std/platform/digest*.en)
	env -i PATH=/nonexistent $(ENOCH) build tools/tokens.en -o $@

# Keep the examples in their cheapest glyph-only spelling.
pack: bin/enoch-tokens
	O200K="$(O200K)" sh tools/pack-examples.sh

check-pack: bin/enoch-tokens
	O200K="$(O200K)" sh tools/pack-examples.sh --check

test-tokens: all check-pack
	mkdir -p build/token-tests
	$(ENOCH) build tests/token-cost.en -o build/token-tests/check
	bin/enoch-tokens check "$(O200K)"
	bin/enoch-tokens check "$(CL100K)"
	sh tests/token-cost.sh "$(O200K)" "$(CL100K)"

replay: all
	env -i PATH=/nonexistent bin/enoch-replay build/bootstrap/compiler.smt2
	env -i PATH=/nonexistent bin/enoch-replay build/bootstrap/machine.smt2
	env -i PATH=/nonexistent bin/enoch-replay build/bootstrap/ownership.smt2
	env -i PATH=/nonexistent bin/enoch-replay build/bootstrap/isa.smt2

# The suite is an Enoch program. It asks this compiler to prove and build
# programs, runs them, and checks both successful and rejected builds.
test bootstrap-test: all
	mkdir -p build/proof-check
	$(ENOCH) build tests/native.en -o build/check
	env -i PATH=/nonexistent ./build/check $(ENOCH)
	$(ENOCH) test std/actorbatch.en
	$(MAKE) coverage test-extended mutation-test

mutation-test: all
	mkdir -p build/proof-check/compiler
	cp bootstrap/*.en build/proof-check/compiler/
	$(ENOCH) build tests/selfhost.en -o build/check-selfhost
	env -i PATH=/nonexistent ./build/check-selfhost $(ENOCH)

verify: all
	$(ENOCH) verify bootstrap/main.en
	$(ENOCH) verify std/actorbatch.en
	$(ENOCH) verify examples/actors/router.en
	$(ENOCH) verify examples/macros/demo.en
	$(ENOCH) verify examples/web.en
	$(ENOCH) verify examples/website.en
	$(ENOCH) verify examples/life.en

coverage: all
	$(ENOCH) coverage tests/coverage.en

ports: all
	$(ENOCH) build tools/ports.en -o build/check-ports
	env -i PATH=/nonexistent ./build/check-ports $(ENOCH) std/py/*.en std/platform/*.en std/*.en

ports-native: all
	$(ENOCH) build tools/ports.en --require-equivalence -o build/check-native-ports
	@work=$$(mktemp -d build/library.XXXXXX) && \
	 env -i PATH=/nonexistent ./build/check-native-ports $(ENOCH) --native "$(NATIVE_ARCH)" "$$work" std/py/*.en std/platform/*.en std/*.en

test-extended: all test-bits test-quest test-lsp test-live test-memory test-backend test-platform test-evidence
	mkdir -p build/proof-check
	$(ENOCH) test tests/spellbook.en
	$(ENOCH) test tests/reals.en
	$(ENOCH) run tests/str.en
	$(ENOCH) test tests/binding_schema.en
	$(ENOCH) coverage tests/distributed.en
	$(ENOCH) coverage tests/mesh.en
	$(ENOCH) run tests/mesh_socket.en
	$(ENOCH) run tests/mesh_runtime.en
	mkdir -p build/actors
	$(ENOCH) build examples/distributed/node.en -o build/actors/node
	$(ENOCH) build tests/distributed_runtime.en -o build/actors/check
	sh tests/distributed.sh build/actors
	$(ENOCH) run tests/repeated.en
	$(ENOCH) run tests/tracing.en $(ENOCH)
	$(ENOCH) build examples/bindings/provider.en -o build/binding-provider
	$(ENOCH) run examples/bindings/caller.en build/binding-provider Enoch
	$(ENOCH) run examples/generic/regress.en $(ENOCH)
	$(ENOCH) run examples/generic/typechecks.en $(ENOCH)
	$(ENOCH) run examples/generic/shapechecks.en $(ENOCH)
	$(ENOCH) run examples/generic/collections.en
	$(ENOCH) run tests/collection-core.en
	$(ENOCH) run tests/collection-order.en
	$(ENOCH) run tests/collection-names.en
	$(ENOCH) run tests/collection-reals.en
	$(ENOCH) run tests/collection-rejections.en $(ENOCH)
	mkdir -p build/proof-check/generic
	$(ENOCH) run tests/generic-capacity.en $(ENOCH) build/proof-check/generic
	$(ENOCH) run examples/declarations/regress.en $(ENOCH)
	$(ENOCH) run examples/lemmas/rejections.en
	$(ENOCH) run tests/plugins.en $(ENOCH)
	$(ENOCH) run examples/traits/order.en
	$(ENOCH) run examples/traits/associated.en
	$(ENOCH) run examples/channels/pipeline.en
	$(ENOCH) run tests/channels.en
	$(ENOCH) build tests/data-readers.en --require-equivalence -o build/proof-check/data-readers
	env -i PATH=/nonexistent build/proof-check/data-readers
	$(ENOCH) build tests/embedded.en -o build/proof-check/embedded
	env -i PATH=/nonexistent build/proof-check/embedded $(ENOCH)
	$(ENOCH) build tests/features.en -o build/proof-check/features
	env -i PATH=/nonexistent build/proof-check/features $(ENOCH) examples/*/rejected/*.bad

test-live: all
	mkdir -p build/proof-check/live
	$(ENOCH) build tests/interpreter.en -o build/proof-check/live/interpreter
	env -i PATH=/nonexistent build/proof-check/live/interpreter bin/enochscript
	$(ENOCH) build tests/inspect.en -o build/proof-check/live/inspect
	env -i PATH=/nonexistent build/proof-check/live/inspect $(ENOCH) build/proof-check/live/edited.en
	$(ENOCH) build tests/doc.en -o build/proof-check/live/doc
	env -i PATH=/nonexistent build/proof-check/live/doc bin/enoch-doc $(ENOCH)
	$(ENOCH) build tests/repl.en -o build/proof-check/live/session
	env -i PATH=/nonexistent build/proof-check/live/session $(ENOCH)
	$(ENOCH) build tests/live.en -o build/proof-check/live/check
	env -i PATH=/nonexistent build/proof-check/live/check $(ENOCH) build/proof-check/live
	$(ENOCH) build tests/live-web.en -o build/proof-check/live/check-web
	env -i PATH=/nonexistent build/proof-check/live/check-web $(ENOCH) build/proof-check/live

test-platform: all
	mkdir -p build/proof-check/platform
	$(ENOCH) run tests/archives.en
	$(ENOCH) run tests/compression.en
	$(ENOCH) run tests/bzip2.en
	$(ENOCH) run tests/platform-data-arithmetic.en
	$(ENOCH) run tests/platform-data-codecs.en
	$(ENOCH) run tests/platform-data-math.en
	$(ENOCH) run tests/platform-data-regex.en
	$(ENOCH) run tests/platform-data-unicode.en
	$(ENOCH) run tests/platform-xml.en
	$(ENOCH) run tests/platform-xmlrpc.en
	$(ENOCH) run tests/platform-html.en
	$(ENOCH) run tests/platform-buffer.en
	$(ENOCH) run tests/platform-logging.en
	sh tests/platform-db.sh $(ENOCH)
	$(ENOCH) run tests/platform-template.en
	$(ENOCH) run tests/platform-template-db.en
	$(ENOCH) run tests/platform-image-raster.en
	$(ENOCH) run tests/platform-image-jpeg.en
	$(ENOCH) run tests/platform-decimal.en
	$(ENOCH) run tests/platform-decimal-limits.en
	$(ENOCH) run tests/platform-toml.en
	$(ENOCH) run tests/platform-config.en
	$(ENOCH) build tests/platform-json-large.en -o build/proof-check/platform/json
	env -i PATH=/nonexistent build/proof-check/platform/json
	env -i PATH=/nonexistent build/proof-check/platform/json string
	env -i PATH=/nonexistent build/proof-check/platform/json escape
	env -i PATH=/nonexistent build/proof-check/platform/json array
	sh tests/platform-rpc.sh $(ENOCH) build
	$(ENOCH) run tests/digests.en
	$(ENOCH) run tests/platform-ed25519.en
	$(ENOCH) run tests/platform-aes.en
	$(ENOCH) run tests/platform-gcm.en
	$(ENOCH) run tests/platform-pq.en
	$(ENOCH) test std/platform/hmac.en
	$(ENOCH) run tests/platform-clock.en
	$(ENOCH) run tests/platform-timezones.en
	$(ENOCH) run tests/platform-timelocale.en
	$(ENOCH) run tests/platform-plist.en
	$(ENOCH) run tests/platform-recordwire.en
	$(ENOCH) run tests/platform-gob.en
	$(ENOCH) build tests/platform-dgram.en -o build/proof-check/platform/udp
	env -i PATH=/nonexistent build/proof-check/platform/udp
	$(ENOCH) build tests/platform-stream.en --require-equivalence --keep-all -o build/proof-check/platform/stream
	sh tests/stream.sh build/proof-check/platform
	sh tests/platform-mail.sh $(ENOCH) build
	$(ENOCH) build tests/dns.en -o build/proof-check/platform/dns
	$(ENOCH) build tests/platform-client.en -o build/proof-check/platform/client
	$(ENOCH) build examples/web.en --require-equivalence --keep-all -o build/proof-check/platform/web
	sh tests/peers.sh build/proof-check/platform
	$(ENOCH) build tests/web-buffers.en --require-equivalence --keep-all -o build/proof-check/platform/web-buffers
	sh tests/web-buffers.sh build/proof-check/platform
	$(ENOCH) build tests/platform-native.en -o build/proof-check/platform/ops
	env -i PATH=/nonexistent ENOCH_TEST=x=y build/proof-check/platform/ops build/proof-check/platform
	$(ENOCH) build tests/platform-files.en -o build/proof-check/platform/files
	env -i PATH=/nonexistent build/proof-check/platform/files build/proof-check/platform
	$(ENOCH) build tests/platform-process.en -o build/proof-check/platform/process
	env -i PATH=/nonexistent HOME=/tmp X=41 Y=42 build/proof-check/platform/process ./build/proof-check/platform/process
	$(ENOCH) build tests/platform-process-report.en --require-equivalence -o build/proof-check/platform/report
	env -i PATH=/nonexistent build/proof-check/platform/report ./build/proof-check/platform/report

test-bzip2-interop: all
	test -n "$(BZIP2)"
	mkdir -p build/proof-check/platform
	$(ENOCH) build tests/bzip2.en --require-equivalence -o build/proof-check/platform/bzip2
	env -i PATH=/nonexistent build/proof-check/platform/bzip2 "$(BZIP2)"

test-provider: all
	mkdir -p build/proof-check/platform
	$(ENOCH) build tests/platform-tls.en -o build/proof-check/platform/tls
	sh tests/tls.sh "$(OPENSSL)" build/proof-check/platform/tls
	$(ENOCH) build tests/signature-provider.en -o build/proof-check/platform/edcheck
	env -i PATH=/nonexistent build/proof-check/platform/edcheck "$(OPENSSL)"

test-memory: all
	mkdir -p build/proof-check/memory
	$(ENOCH) test bootstrap/certarenaownership.en
	$(ENOCH) run tests/memory-heap.en 512
	$(ENOCH) run tests/memory-vector.en
	$(ENOCH) run tests/eval-iterations.en
	$(ENOCH) build tests/memory.en -o build/proof-check/memory/driver
	$(ENOCH) build tests/memory-probe.en -o build/proof-check/memory/probe
	$(ENOCH) build tests/memory-tiny.en -o build/proof-check/memory/tiny
	env -i PATH=/nonexistent build/proof-check/memory/driver build/proof-check/memory/probe build/proof-check/memory/tiny build/proof-check/memory
	$(ENOCH) build tests/memory-limits.en -o build/proof-check/memory/limits
	env -i PATH=/nonexistent build/proof-check/memory/limits build/proof-check/memory/limits build/proof-check/memory
	$(ENOCH) run tests/memory-strings.en
	$(ENOCH) run tests/loop-storage.en
	$(ENOCH) run tests/loop-carry.en
	$(ENOCH) run tests/memory-report.en
	$(ENOCH) run tests/memory-isolate.en
	$(ENOCH) run tests/memory-trim.en
	$(ENOCH) build bench/memory/regions.en -o build/proof-check/memory/regions
	$(ENOCH) build bench/memory/sweep.en -o build/proof-check/memory/sweep
	env -i PATH=/nonexistent build/proof-check/memory/sweep --check build/proof-check/memory/regions

test-backend: all
	mkdir -p build/proof-check
	$(ENOCH) test bootstrap/certisalaw.en
	$(ENOCH) build tests/backend-solver.en -o build/proof-check/solver-test
	env -i PATH=/nonexistent build/proof-check/solver-test
	env -i PATH=/nonexistent build/proof-check/solver-test <&- >&-
	env -i PATH=/nonexistent build/proof-check/solver-test <&- >&- 2>&-
	$(ENOCH) build tests/proof-batch.en --require-equivalence -o build/proof-check/solver-batch
	env -i PATH=/nonexistent build/proof-check/solver-batch
	env -i PATH=/nonexistent build/proof-check/solver-batch <&- >&- 2>&-
	$(ENOCH) build tests/proof-steps.en -o build/proof-check/solver-steps
	env -i PATH=/nonexistent build/proof-check/solver-steps
	$(ENOCH) build tests/proof-cli.en -o build/proof-check/solver-cli
	env -i PATH=/nonexistent build/proof-check/solver-cli $(ENOCH)
	$(ENOCH) run tests/backend-files.en build/proof-check
	$(ENOCH) run tests/backend-packets.en
	$(ENOCH) run tests/backend-arena.en
	$(ENOCH) run tests/backend-proof.en
	$(ENOCH) run tests/backend-calls.en
	$(ENOCH) run tests/backend-batch.en
	$(ENOCH) run tests/backend-text.en
	$(ENOCH) run tests/backend-borrowed.en
	$(ENOCH) run tests/backend-aggregates.en
	$(ENOCH) run tests/backend-packing.en
	$(ENOCH) run tests/backend-storage.en
	$(ENOCH) run tests/backend-reductions.en
	$(ENOCH) run tests/backend-collections.en
	$(ENOCH) run tests/backend-callbacks.en
	$(ENOCH) run tests/backend-vectors.en
	$(ENOCH) run tests/backend-empty.en
	$(ENOCH) run tests/backend-iteration.en
	$(ENOCH) run tests/backend-updates.en
	$(ENOCH) run tests/backend-strings.en
	$(ENOCH) run tests/backend-arguments.en
	$(ENOCH) run tests/backend-scatter.en
	$(ENOCH) run tests/backend-bounds.en
	$(ENOCH) run tests/backend-floats.en
	$(ENOCH) run tests/backend-format.en
	$(ENOCH) run tests/backend-fill.en
	$(ENOCH) run tests/backend-numeric.en
	$(ENOCH) run tests/backend-tasks.en
	$(ENOCH) run tests/backend-threads.en
	$(ENOCH) run tests/backend-generators.en
	$(ENOCH) run tests/backend-isolate.en
	$(ENOCH) run tests/backend-isoguards.en
	$(ENOCH) run tests/backend-patterns.en
	$(ENOCH) run tests/backend-effects.en
	$(ENOCH) run tests/backend-effect-guards.en
	$(ENOCH) build tools/runtime-abi.en -o build/proof-check/runtime-abi
	env -i PATH=/nonexistent build/proof-check/runtime-abi > build/proof-check/proposed-abi.en
	cmp bootstrap/certabitable.en build/proof-check/proposed-abi.en
	$(ENOCH) run tests/backend-fold.en
	$(ENOCH) run tests/backend-bytes.en
	$(ENOCH) run tests/pruning.en $(ENOCH)
	$(ENOCH) build tests/toolchain.en -o build/proof-check/toolchain
	env -i PATH=/nonexistent build/proof-check/toolchain $(ENOCH) ./bin/enoch-proof
	$(ENOCH) build tests/words.en -o build/proof-check/wordcheck
	env -i PATH=/nonexistent build/proof-check/wordcheck $(ENOCH) ./bin/enoch-proof
	$(ENOCH) build tests/wrap-law.en --require-equivalence --keep-all -o build/proof-check/wrap-law
	env -i PATH=/nonexistent build/proof-check/wrap-law build/proof-check/residue.smt2
	env -i PATH=/nonexistent ./bin/enoch-replay build/proof-check/residue.smt2
	$(ENOCH) build tests/proof-stream.en -o build/proof-check/grouped
	env -i PATH=/nonexistent build/proof-check/grouped $(ENOCH)
	$(ENOCH) build tests/machine-stream.en -o build/proof-check/machine-groups
	env -i PATH=/nonexistent build/proof-check/machine-groups $(ENOCH) ./bin/enoch-replay
	$(MAKE) test-strict

test-strict: all
	mkdir -p build/proof-check
	$(ENOCH) build tests/strict-suite.en -o build/proof-check/check-strict
	env -i PATH=/nonexistent build/proof-check/check-strict $(ENOCH) ./bin/enoch-replay \
		tests/backend-bytes.en tests/backend-borrowed.en tests/backend-aggregates.en \
		tests/backend-storage.en tests/backend-reductions.en tests/backend-collections.en \
		tests/backend-callbacks.en tests/backend-vectors.en tests/backend-empty.en tests/backend-iteration.en \
		tests/backend-updates.en tests/backend-strings.en tests/backend-arguments.en \
		tests/backend-scatter.en tests/backend-bounds.en tests/backend-floats.en \
		tests/backend-isolate.en tests/backend-patterns.en tests/backend-effects.en \
		tests/backend-fill.en tests/backend-numeric.en tests/backend-format.en \
		tests/backend-generators.en tests/backend-tasks.en examples/parallel.en \
		examples/actors/dispatch.en examples/actors/router.en examples/actors/ring.en \
		examples/enums/division.en --service examples/web.en

compiler-coverage: all
	mkdir -p build/audit/maps
	$(ENOCH) build tools/coverage.en -o build/audit/cov
	$(ENOCH) build tools/coverage-run.en -o build/audit/run
	$(ENOCH) build tools/coverage_native.en -o build/audit/native
	$(ENOCH) build tools/world.en -o build/audit/world
	$(ENOCH) build tools/coverage-gate.en -o build/audit/gate
	$(ENOCH) build tools/coverage_reach.en -o build/audit/reach
	$(ENOCH) build tools/coverage_finite.en -o build/audit/finite
	$(ENOCH) build tools/coverage-files.en -o build/audit/files
	$(ENOCH) build tools/coverage_evidence.en -o build/audit/evidence
	env -i PATH=/nonexistent build/audit/run $(ENOCH) build/audit/cov bootstrap/main.en build/audit/maps tests/closed/*.en --exercise build/audit/native build/audit/world
	env -i PATH=/nonexistent build/audit/evidence bootstrap/main.en build/audit/reach build/audit/finite build/audit/explained --run build/audit/maps
	env -i PATH=/nonexistent build/audit/files bootstrap/main.en build/audit/maps > build/audit/by-file.tsv
	env -i PATH=/nonexistent build/audit/files bootstrap/main.en build/audit/maps --gaps > build/audit/site-gaps.tsv

# The writer, reader and effect-guard fixtures have their own program
# roots. Coverage here cannot increase the compiler's closed-test counts.
evidence-coverage: all
	mkdir -p build/audit/subjects build/audit/writer build/audit/reader build/audit/effects build/audit/proof build/audit/entry
	$(ENOCH) build tools/coverage.en -o build/audit/subject-cov
	$(ENOCH) build tools/coverage-run.en -o build/audit/subject-run
	$(ENOCH) build tools/coverage-files.en -o build/audit/subject-files
	$(ENOCH) build tools/coverage_witness.en -o build/audit/standalone
	env -i PATH=/nonexistent build/audit/standalone $(ENOCH) tools/witness.en tools/audit.en build/audit/subjects tests/backend-effect-guards.en tools/proof.en tools/closed.en
	env -i PATH=/nonexistent build/audit/subject-run $(ENOCH) build/audit/subject-cov tools/audit.en build/audit/reader tests/closed-audit/*.en --native build/audit/subjects/standalone-audit.hits
	env -i PATH=/nonexistent build/audit/subject-run $(ENOCH) build/audit/subject-cov tools/witness.en build/audit/writer tests/closed-audit/*.en tests/closed-witness/*.en --native build/audit/subjects/standalone-witness.hits
	env -i PATH=/nonexistent build/audit/subject-run $(ENOCH) build/audit/subject-cov tests/backend-effect-guards.en build/audit/effects tests/closed/cert_effects.en tests/closed/cert_jobs.en tests/closed/cert_generator_fields.en tests/closed/cert_suspension_jobs.en tests/closed/cert_actor_boundary.en --native build/audit/subjects/standalone-effects.hits
	env -i PATH=/nonexistent build/audit/subject-files tools/audit.en build/audit/reader > build/audit/reader-files.tsv
	env -i PATH=/nonexistent build/audit/subject-files tools/witness.en build/audit/writer > build/audit/writer-files.tsv
	env -i PATH=/nonexistent build/audit/subject-files tests/backend-effect-guards.en build/audit/effects > build/audit/effects-files.tsv
	env -i PATH=/nonexistent build/audit/subject-run $(ENOCH) build/audit/subject-cov tools/proof.en build/audit/proof tests/closed-proof/*.en --native build/audit/subjects/standalone-proof.hits
	env -i PATH=/nonexistent build/audit/subject-files tools/proof.en build/audit/proof > build/audit/proof-files.tsv
	env -i PATH=/nonexistent build/audit/subject-run $(ENOCH) build/audit/subject-cov tools/closed.en build/audit/entry tests/closed-entry/*.en tests/closed/reduce_print.en tests/closed-audit/*.en --native build/audit/subjects/standalone-entry.hits
	env -i PATH=/nonexistent build/audit/subject-files tools/closed.en build/audit/entry > build/audit/entry-files.tsv

# Keep the baseline explicit. An ordinary run must never overwrite it.
coverage-record:
	env -i PATH=/nonexistent build/audit/gate create bootstrap/main.en build/audit/maps build/audit/compiler.gate

coverage-check:
	env -i PATH=/nonexistent build/audit/gate check bootstrap/main.en build/audit/maps build/audit/compiler.gate

web-bench: all
	mkdir -p build/web-test
	$(ENOCH) build examples/web.en --require-equivalence --keep-all -o build/web-test/web
	$(ENOCH) build bench/web/client.en --require-equivalence --keep-all -o build/web-test/client
	sh bench/web/run.sh

# Rust is used only to produce the three comparison images. The harness,
# clocks, process management, comparisons and statistics are all Enoch.
bench versus: all
	mkdir -p build/versus
	$(ENOCH) build bench/versus/run.en -o build/versus/controller
	$(ENOCH) build bench/kernels/loop.en -o build/versus/loop-enoch
	$(ENOCH) build bench/versus/mandelbrot.en -o build/versus/mandelbrot-enoch
	$(ENOCH) build bench/versus/actors.en -o build/versus/actors-enoch
	$(RUSTC) -Vv > build/versus/rust-version.txt
	$(RUSTC) -C opt-level=3 -C target-cpu=native bench/kernels/loop.rs -o build/versus/loop-rust
	$(RUSTC) -C opt-level=3 -C target-cpu=native bench/versus/mandelbrot.rs -o build/versus/mandelbrot-rust
	$(RUSTC) -C opt-level=3 -C target-cpu=native bench/versus/actors.rs -o build/versus/actors-rust
	env -i PATH=/nonexistent ./build/versus/controller --smoke > build/versus/smoke.tsv
	env -i PATH=/nonexistent ./build/versus/controller --full > build/versus/results.tsv
	@grep '^median' build/versus/results.tsv

clean:
	rm -rf bin build
