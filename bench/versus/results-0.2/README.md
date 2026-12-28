# Native comparison on Apple M1 Pro

The Enoch compiler, native runtime, process and timing driver, result checks, order statistics and TSV writer were all built from Enoch source. Rust compiled only the three Rust programs. The [controller](../run.en) ran with an empty environment apart from `PATH=/nonexistent`. Its compiler had reproduced identical optimized stages 2 and 3 and has SHA-256 `dd305a3087e0e1530837b46de3141115418f1aff5d405beadf867459077e9398`.

Full run on macOS 14.2.1, ARM64, Rust 1.85.0 with `-C opt-level=3 -C target-cpu=native`. Both subjects matched their expected answers in every measured pair and warmup. See [raw full trials](results.tsv), [correctness smoke](smoke.tsv), [compiler and input hashes](environment.txt), [Rust details](rust-version.txt), and [reproduction instructions](../README.md).

| Case | Workers | Enoch median ms | Rust median ms | Median paired Enoch/Rust |
| --- | ---: | ---: | ---: | ---: |
| Integer mix | 1 | 117.453 | 117.823 | 1.000 |
| Mandelbrot | 1 | 93.537 | 94.958 | 0.986 |
| CPU-heavy actors | 1 | 212.440 | 212.842 | 1.000 |
| CPU-heavy actors | 2 | 110.593 | 109.798 | 1.007 |
| CPU-heavy actors | 4 | 58.837 | 59.343 | 0.988 |
| Light actors | 1 | 12.683 | 12.425 | 1.020 |
| Light actors | 2 | 19.933 | 53.428 | 0.376 |
| Light actors | 4 | 27.386 | 68.211 | 0.428 |

Each case ran a warmup and ten alternating-order timed pairs. The last column is the median of ratios calculated on each pair. A value below 1 means Enoch took less elapsed time on that measure. Both full sets include fresh process startup and output capture.

The single-worker light case was faster in Rust. For light messages, neither implementation improved its own one-worker time by adding workers on this workload. Enoch used a native one-reply batch specialization and workers in separate processes. Rust used scoped threads with grouped messages and bounded channels. These differences matter to the results. The numbers are evidence for this specific balanced ring and two arithmetic kernels. They cannot establish universal performance parity.
