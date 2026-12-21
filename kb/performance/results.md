---
id: perf-results
type: permanent
tags: [performance, benchmarks]
---
# Results

> **In one line:** the measured numbers, on a 2-socket Intel Xeon Gold 5415+ with publisher and subscriber pinned to
> cores 9 and 10 of the same socket, after a warm-up, as medians.

## Request/response between two processes (64 B, half round trip, iceoryx2's loop)
| Variant | Mean | p50 / p99 / p99.9 | × floor |
|---|---|---|---|
| zec_direct | 180 ns | 210 / 366 / 403 ns | 1.5 |
| iceoryx2 0.10.1, `ipc` | 391 ns | — | 3.3 |
| iceoryx2 0.10.1, `ipc_threadsafe` | 361 ns | — | 3.1 |
| Hardware floor: one cache line passed back and forth | 118 ns | — | 1.0 |

Medians of 21 runs. iceoryx2 reports only means.

## By payload size (mean ns, medians of 5 runs, December 2026)
| | 16 B | 64 B | 1024 B | 4096 B |
|---|---|---|---|---|
| zec_direct | 191 | 180 | 165 | 188 |
| iceoryx2 `ipc` | 412 | 393 | 399 | 408 |
| iceoryx2 `ipc_threadsafe` | 347 | 375 | 381 | 375 |
| floor | 119 | 113 | 117 | 118 |

## Streaming between two processes
- One way at a fixed rate (ns, p50 / p99 / p99.9; lost):
  - 1 M/s: 209 / 379 / 620, 0.00 %;
  - 2.5 M/s: 209 / 404 / 1220, 0.00 %;
  - 4 M/s: 228 / 468 / 1452, 0.01 %;
  - 5 M/s: 254 / 840 / 2935, 0.01 %.
- Saturation for 1 s:
  - queue: 7.69 M/s published, 6.49 M/s received, age p50 4.6 µs;
  - latest: 7.30 M/s published, 2.09 M/s received, age p50 0.25 µs.
- The publisher is never slowed down by its subscriber; a queue that cannot keep up stays full and counts its losses.

## In one process (`bench_direct`)
- CPU per sample on one core (loan, publish, take, release): 21 ns with queue delivery, 30 ns with latest.
- Subscriber working 2 µs per sample: the sample it takes is 0.26 µs old with latest delivery, 69 µs with a queue.

## Reproduce
1. Build Release: `cmake -DCMAKE_BUILD_TYPE=Release -DZC_BUILD_BENCH=ON` (the default, Debug, compiles the
   benchmarks without optimisation).
2. Run `bench_ipc --mode direct [--pingpong] [--latest] [--period-ns N] --cpu-pub 9 --cpu-sub 10`, and `bench_direct`.
3. `bench/run_bench_ipc.py` runs the size and rate matrix. `CPU_A=9 CPU_B=10 bench/run_pingpong_vs_iceoryx2.sh`
   runs the iceoryx2 comparison, and `bench_floor --cpu-a 9 --cpu-b 10` measures the floor.

The data behind the generated pages: [`src/bench_final.json`](../../src/bench_final.json) and
[`guide/data/pingpong_iceoryx2.json`](../../guide/data/pingpong_iceoryx2.json).

## Links
- child_of → [Performance](README.md)
- related → [vs iceoryx2](vs-iceoryx2.md)
