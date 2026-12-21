---
id: area-performance
type: structure
tags: [performance]
---
# Performance

> **In one line:** 180 ns request/response between two processes, 1.5× the cost of moving one cache line between
> the two cores and 2.2× faster than iceoryx2. The payload size does not matter, because nothing is copied.

## Key facts
- Request/response (64 B, half round trip): zec_direct 180 ns, iceoryx2 `ipc` 391–393 ns, hardware floor 113–118 ns.
- About two thirds of the gap to iceoryx2 is cache lines that both cores write in its protocol; the rest is code
  (3.9× as many instructions per sample).
- On one core, a sample costs 21 ns of CPU (30 ns with latest delivery) for loan, publish, take and release.
- With latest delivery a slow subscriber takes samples 0.26 µs old, against 69 µs with a queue.
- Numbers come from one machine: a 2-socket Intel Xeon Gold 5415+, Linux 6.17, GCC 13.3 `-O2 -DNDEBUG`, cores 9
  and 10.

## Notes
| Note | Answers |
|---|---|
| [Results](results.md) | What was measured, under which conditions, and how to reproduce it? |
| [vs iceoryx2](vs-iceoryx2.md) | How is the comparison made fair, and where does the difference come from? |
| [Design for speed](design-for-speed.md) | Which design choices keep the bookkeeping cheap? |

## Go deeper
- [`zc_direct.html`](../../zc_direct.html), section 10 (Performance).
- [`index.html`](../../index.html), Comparison (measured numbers and the feature matrix of ten libraries).

## Links
- child_of → [Knowledge base](../README.md)
- related → [Rating](../isolation/rating.md)
