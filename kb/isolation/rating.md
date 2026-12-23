---
id: iso-rating
type: permanent
tags: [isolation, assessment]
---
# Rating

> **In one line:** 8 out of 10 overall (self-assessed): design 9, freedom from interference 6, usability 9,
> performance 9. The weak point is the process rendezvous, not the data path.

| Criterion | Score | Why, and why not 10 |
|---|---|---|
| Design | 9 | One writer per shared word (except the mailbox, whose two parties swap it); epochs; fresh objects per incarnation; recovery only on proof. Not 10: the process rendezvous trusts a socket name nobody owns and accepts connections before checking them. |
| Freedom from interference | 6 | The data path holds: a subscriber process can write nothing another party reads unchecked, and a faulty one is cut off alone. The rendezvous does not hold against other local processes yet (takeover, flood, squatting). Fixing these three would bring it to 9. |
| Usability | 9 | RAII loans and samples; misuse refused and counted; explicit states and refusals; two rendezvous; Writers and Readers generated from an IDL, with checked views; programs that check their own claims. Not 10: a rarely publishing publisher must call `collect()` now and then, and the process rendezvous is Linux-only. |
| Performance | 9 | 2.2× faster than iceoryx2 at 1.5× the cost of moving one cache line between the two cores; the payload size makes no difference; latest delivery keeps slow subscribers fresh. Not 10: isolation costs CPU time (21 ns per sample on one core, 30 ns with latest delivery). |
| **Overall** | **8** | Held back by the rendezvous gaps; none of the other limits weakens freedom from interference. |

## Links
- child_of → [Freedom from interference](README.md)
- related → [Gaps](gaps.md)
- related → [Results](../performance/results.md)
