---
id: perf-design-for-speed
type: permanent
tags: [performance, decisions, cache]
---
# Design for speed

> **In one line:** between cores, time goes to cache lines changing owner (60 to 100 ns each), not to instructions,
> so the bookkeeping that isolation needs is laid out to move as few lines as possible.

| Decision | Effect |
|---|---|
| Sample numbers ride in the descriptor's 16-bit tag, as the gap before the sample; only a gap of 65535 or more uses the side table. | Numbering costs no extra cache line. A separate sequence table, measured as an alternative, cost 55 to 60 ns per hop. |
| Returns are collected in batches of `kReapBatch = min(8, grant)`, one cache line of used-ring entries. | The subscriber's used ring stays in its own cache; the publisher reads it once per batch, not on every loan. |
| A channel's lifecycle is one 64-bit status word, `(epoch << 32) \| phase`. | An empty poll costs one load of a line that does not change while the channel serves. |
| `load_once()` copies whole aligned words. | Byte-wise volatile copies defeat store-to-load forwarding (measured: 5 to 10 ns per sample). |
| Samples are constructed in place inside the `optional`; rare paths (`close`, `fault`, `admit`) are marked cold. | Fewer instructions and register spills in the hot functions. |
| Latest delivery looks at the mailbox before swapping it. | Polling an empty mailbox keeps its cache line shared. |
| One writer per shared line, and information flows one way per line. | No line is written by both cores per sample; this is most of the gap to iceoryx2. |

## How to check a change
- Measure `bench_direct` (cost per sample) and `bench_ipc --pingpong` before and after, in a Release build.
- Pin the cores, warm up, and rotate the variants; single runs on this machine differ by up to 20 %.

## Links
- child_of → [Performance](README.md)
- related → [Queue delivery](../protocols/queue-delivery.md)
- related → [vs iceoryx2](vs-iceoryx2.md)
