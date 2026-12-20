---
id: arch-components
type: permanent
tags: [architecture, classes]
---
# Components

> **In one line:** `Publisher` and `Subscriber` are facades; each fact they track belongs to exactly one smaller
> class, which returns a result and leaves the reaction to the facade.

## Publisher side
| Class | Owns | Does not know |
|---|---|---|
| `BufferLedger` | For every buffer: free, loaned or held (`free_` FIFO queue, `in_free_`, `loaned_`, `holders_` mask, `generation_`, `loans_out_`); the audit. | channels, rings, subscribers |
| `ChannelTx` (one per slot) | The ring (`TxRing`), `held_`, sample numbers, the latest offer, statistics; `deliver`, `collect_returns`, `release`. | phases, epochs; it never closes a channel itself |
| `Membership` | Per slot: phase, epoch, subscriber block; the status words; the masks `serving_`, `open_` (shown as `joining()`) and `wakeups_`; `open`, `admit`, `close`. | rings, buffers |
| `WakeProtocol` | The sleeping and waking halves of `wait_for()` and their paired fences. | everything else |

## Subscriber side
| Class | Owns |
|---|---|
| `Subscription` | The join protocol: meet the publisher, quote the epoch, follow the status word, announce the leave (`state_`, `epoch_`, `incarnation_`). |
| `RxRing` | The subscriber's half of the ring: bounded `take`, duplicate refusal, guarded `give_back`, the set of held ids. |
| `IntrusiveList` | The live `Sample`s, so that a destroyed subscriber can empty them. |

## Details
- A fault does not call back into the code that found it: `ChannelTx::deliver()` returns `kFaulted`, and the
  `Publisher` closes the channel.
- `Publisher::check_invariants()` audits the ledger. Every buffer is exactly one of loaned, free or held. Per channel,
  the buffers that name the channel as a holder number exactly `held`, and the ring agrees.
- Publishers and subscribers cannot be moved or copied. A rendezvous returns them by value through C++17's
  guaranteed copy elision: `auto pub = domain.publisher();`.
- A `Publisher` and its loans belong to one thread, and so do a `Subscriber` and its samples.

## Evidence
- [`communication/`](https://github.com/obradovicn/zc/tree/master/include/zc/direct/communication),
  [`control/`](https://github.com/obradovicn/zc/tree/master/include/zc/direct/control)
- Tests: `tests/direct/communication/test_ledger.cpp`, `test_ring.cpp`; `tests/direct/control/test_membership.cpp`;
  `tests/direct/common/test_intrusive_list.cpp`.

## Links
- child_of → [Architecture](README.md)
- related → [Units](units.md)
- related → [Returns and grant](../protocols/returns-and-grant.md)
