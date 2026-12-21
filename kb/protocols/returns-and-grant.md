---
id: proto-returns-and-grant
type: permanent
tags: [protocols, ring, grant, buffers]
---
# Returns and grant

> **In one line:** a subscriber returns every buffer through its own used ring, the publisher collects returns in
> batches, and `held` counts everything a channel has out, up to `kGrant`.

## The way back
1. `~Sample()` or `Sample::release()` calls `Subscriber::release()`, which calls `RxRing::give_back()`. That checks
   the id against the subscriber's own set of held ids, refusing and counting double or foreign releases, and
   release-stores it into the subscriber's used ring.
2. `TxRing::reap()` accepts only ids that are out: exposed (queue) or prepared (latest offer). Anything else faults
   that channel.
3. `ChannelTx::collect_returns()` does `held − 1` for each return, clears its offer record if the returned id is the
   current offer, and calls `BufferLedger::drop_holder()`.
4. A buffer returns to the back of the FIFO free list when its last holder has dropped it.

**When the publisher collects:**
- `loan()` collects a channel only once it has `kReapBatch = min(kGrant, 8)` out;
- `collect()` collects everything;
- `room()` collects when the grant looks full.

## What `held` counts
Posted, offered, taken, and returned but not yet collected, per channel, at most `kGrant`.
- **Queue:** a full grant means the sample is dropped for that subscriber (`dropped` + 1).
- **Latest:** each publish first withdraws an untaken offer (`held − 1`, `superseded` + 1), then offers the new
  sample if `room()` allows (`held + 1`). Holding a taken sample therefore uses one unit of grant, and an offer
  another.

Latest delivery with `kGrant = 2`, numbers in the order published:

| Event | held | Result |
|---|---|---|
| publish #1 | 1 | #1 offered |
| publish #2 | 1 | #1 withdrawn (superseded), #2 offered |
| take | 1 | the subscriber holds #2; the mailbox is empty |
| publish #3 | 2 | the mailbox was empty (taken), so #3 is offered |
| publish #4 | 2 | #3 withdrawn, #4 offered |
| release #2 | 2 | #2 is on the used ring, not yet collected |
| `loan()`, publish #5 | 1 | `loan()` collects #2 (held reached `kReapBatch`); #4 withdrawn; #5 offered |

With `kGrant = 1`, a held sample blocks new offers (they are dropped) until it is returned and collected.

## Why the publisher never starves
The pool has at least `kSubscribers × kGrant + kWorking` buffers, the isolation minimum. Even if every subscriber
holds its whole grant, the application still finds `kWorking` free buffers.

## Evidence
- [`communication/channel_tx.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/channel_tx.hpp)
  (`collect_returns`, `room`, `offer_latest`),
  [`communication/buffer_ledger.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/buffer_ledger.hpp).
- Tests: `direct_a_subscriber_holding_its_grant_costs_nobody_else`, `latest_respects_the_grant_and_resumes_after_a_release`,
  `ledger_frees_a_buffer_only_when_its_last_holder_lets_go`, `ring_publisher_side_refuses_impossible_returns`,
  `ring_subscriber_side_drops_double_and_foreign_releases`.

## Links
- child_of → [Protocols](README.md)
- related → [Queue delivery](queue-delivery.md)
- related → [Latest delivery](latest-delivery.md)
- related → [Config and names](../architecture/config-and-names.md)
