---
id: proto-queue-delivery
type: permanent
tags: [protocols, ring, delivery]
---
# Queue delivery

> **In one line:** the publisher writes a descriptor into the channel's table and releases it on the avail ring; the
> subscriber acquires the avail index, copies the descriptor once, checks it, and reads the buffer in place.

## Publisher: `ChannelTx::deliver()`
1. `room()`: when `held` has reached `kGrant`, collect this channel's returns. If the grant is still full, count a
   drop and skip this subscriber.
2. `TxRing::prepare(addr, len, id, tag)` writes the descriptor. Its 16-bit `tag` is the gap, the number of samples
   not posted to this subscriber since the previous one. A gap of 65535 or more writes the tag `kLongGap` and the
   exact sample number into `seq[d]`.
3. `TxRing::expose(d)` writes the ring entry, then stores `avail.idx` with release.
4. `held + 1`.

## Subscriber: `take()` → `take_raw()` → `RxRing::take()`
1. Acquire-load `avail.idx` from its channel in the publisher's block.
2. Refuse an index that claims more than can be out (the ring is then unusable: `kBroken`).
3. Copy the ring entry and the descriptor once (`load_once`), and refuse an id it was given before.
4. `Layout::buffer_of(addr, len)` accepts only a range inside one buffer of the pool.
5. Construct the `Sample` in place, with `seq()` and `skipped()` computed from the tag.

The ring pointers are set when the `Subscriber` is constructed:
`ring_.reset(chan.desc, &chan.avail, &own->used)`. `has_sample()`, `wait_for()` and `refresh()` only peek at the
index (`has_posted()`).

## Properties
- Samples arrive in publish order. Every loss is visible to the subscriber (`Sample::skipped()`, `stats().skipped`)
  and counted in the channel's `dropped` counter.
- The publisher never waits: a full grant drops for that subscriber only.
- A forged or flooded avail ring breaks that channel only.

## Evidence
- [`communication/channel_tx.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/channel_tx.hpp)
  (`deliver`, `room`),
  [`communication/tx_ring.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/tx_ring.hpp),
  [`communication/rx_ring.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/rx_ring.hpp),
  [`communication/subscriber.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/subscriber.hpp)
  (`take_raw`).
- Tests: `ring_subscriber_side_refuses_a_flooded_avail_index_at_once`,
  `ring_subscriber_side_refuses_a_descriptor_handed_out_twice`, `direct_loss_is_visible_to_the_subscriber_itself`,
  `direct_a_gap_too_long_for_the_descriptor_tag_is_still_exact`,
  `threads_queue_subscribers_get_samples_intact_in_order_and_accounted`.

## Links
- child_of → [Protocols](README.md)
- related → [Returns and grant](returns-and-grant.md)
- related → [Design for speed](../performance/design-for-speed.md)
