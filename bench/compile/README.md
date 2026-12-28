# Measuring compiler time and memory

Run `make compiler-bench` from a checkout matching the installed compiler. It runs two paired self-builds by default. The initial pair uses four solver workers then one, and the order reverses in the next pair. `COMPILE_PAIRS=5` selects five pairs. Each measured output must equal the complete bytes of the installed compiler. No output from one trial can authorize the next.

The [controller](run.en) obtains the elapsed clock, starts a fresh native compiler, waits for it to complete, stops the clock and compares the output. Timings include startup, reading the compiler source, source proofs, all declared closed tests, machine translation checks, code generation and saving a compact executable. The additional full-inventory run requested by `--require-equivalence` is outside this workload.

The [sampler](watch.en) runs separately. It reads PID, parent PID and resident KiB from `ps` at intervals of approximately 125 ms plus sampling overhead. It keeps only the controller's child compiler, direct children of that compiler, and their children. The controller itself, the sampler and unrelated processes are excluded. The source files are local and code generation needs no network access. A POSIX [launcher](collect.sh) starts the two Enoch executables. All calculations and validation are in Enoch.

Each run produces three tab-separated files under a new `build/compile/results.*` directory.

| File | Contents |
| --- | --- |
| `builds.tsv` | Trial number, worker limit, elapsed nanoseconds and exact output size |
| `rss.tsv` | Individual samples with compiler, direct child and grandchild RSS, count of descendants and instantaneous sum |
| `summary.tsv` | Median elapsed time and sampled peaks for each solver setting |

The [report program](report.en) rejects an incomplete pair, a missing observation, inconsistent byte counts and samples in the wrong order. It rounds a half-nanosecond median down. RSS can double-count executable and copy-on-write pages. A periodic sample can also miss a short peak. Treat sampled sums as a process-accounting diagnostic, separate from any fixed memory requirement.

For a shorter integration run after building the three tools, use this command. It warms up once and compares subsequent outputs against an identical build of the archive tests.

~~~sh
sh bench/compile/collect.sh build/compile ./bin/enochc 1 --smoke
~~~
