# Native HTTP server on loopback

Run `make web-bench`. The [server](../../examples/web.en) and [client](client.en) are Enoch programs. The [launcher](run.sh) starts one worker on an ephemeral loopback port and stops it after the client returns. The client makes every request, checks every response byte and calculates elapsed times and medians.

The initial checks cover GET, HEAD, query stripping, missing Host, an unsupported method and a two-request pipeline. Each measured connection requests `/health` one or more times and closes on its last request. A wrong response, timeout or partial response fails the run. The clock includes TCP setup, transfers and client validation. It excludes compilation and server startup.

The [recorded build](results-strict/environment.txt) ran on macOS ARM64 on an Apple M1 Pro. Both programs were compiled with the full inventory retained and machine equivalence required.

| Pipeline depth | Connections per trial | Requests per trial | Median elapsed | Requests/s at median |
| ---: | ---: | ---: | ---: | ---: |
| [1](results-strict/http-1.tsv) | 512 | 512 | 37.690 ms | 13,584 |
| [64](results-strict/http-64.tsv) | 512 | 32,768 | 59.024 ms | 555,164 |
| [128](results-strict/http-128.tsv) | 512 | 65,536 | 79.603 ms | 823,285 |

Each row uses nine trials after a warmup. Larger pipelines amortize connection setup over many responses. The highest number is a throughput result for a small local response. It says little about single-request latency, TLS, internet clients or applications that access a database.
