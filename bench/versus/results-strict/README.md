# Strict-bootstrap comparison

The [test environment](environment.txt) was an Apple M1 Pro on macOS 14.2.1 with [Rust 1.85.0](rust-version.txt). All three recorded Enoch compiler images have SHA-256 `d64efc294c394ea04d4fbfc91b3d386f7a7387445314a33596827f340f33a183`. The two fixed-point builds required complete machine validation. The compiler used for this run verified 2,072 functions with 31,051 source obligations, 1,279 consistency checks and 163 closed tests.

[The native Enoch controller](../run.en) times process creation, execution and output capture, checks the exact answers and computes medians. Rust is used for the three comparison subjects. Each of the eight cases includes one excluded warmup and ten timed pairs with the order alternated. All answers matched in the [smoke run](smoke.tsv) and [full run](results.tsv).

| Case | Workers | Enoch median, ms | Rust median, ms | Median paired Enoch/Rust |
| --- | ---: | ---: | ---: | ---: |
| Integer mix | 1 | 118.089 | 118.474 | 0.998 |
| Mandelbrot | 1 | 94.202 | 95.447 | 0.985 |
| CPU-heavy actors | 1 | 210.568 | 210.394 | 1.001 |
| CPU-heavy actors | 2 | 108.691 | 108.702 | 1.001 |
| CPU-heavy actors | 4 | 58.158 | 58.801 | 0.994 |
| Lightweight actors | 1 | 12.541 | 12.223 | 1.023 |
| Lightweight actors | 2 | 15.108 | 52.281 | 0.292 |
| Lightweight actors | 4 | 31.515 | 74.879 | 0.411 |

The ratio is the median of the ten individual ratios. It can differ from the ratio of the two time columns. Values below one favor Enoch. Rust was slightly faster on single-worker lightweight dispatch. In both implementations that workload took longer with more workers. Enoch uses a specialized one-reply kernel and process workers on this target. Rust uses scoped threads and grouped bounded channels. The results characterize these implementations on this host. See [reproduction instructions](../README.md).
