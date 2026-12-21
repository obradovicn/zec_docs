---
id: proto-latest-delivery
type: permanent
tags: [protocols, latest, mailbox]
---
# Latest delivery

> **In one line:** the publisher offers each new sample through a 64-bit mailbox word and withdraws the previous offer
> if it is still untaken; whoever swaps the word to 0 first owns its content.

## The mailbox
- A separate shared object per subscriber, holding one word: 0 means empty, else `(seq << 16) | desc`.
- `desc` indexes `channel[slot].desc[desc]` in the publisher's block. That descriptor is written (prepared) but never
  exposed on the avail ring, and its `addr` is the buffer's offset in the pool.
- It is the only word two parties write, and it lives in an object of its own, shared by exactly these two.

## Publisher: `ChannelTx::offer_latest()`
1. `withdraw_offer()`: swap the word to 0 (`exchange`, acq_rel). What comes back decides:
   - its own offer: nobody took it, so revoke the descriptor, `held − 1`, count it as superseded, and drop the
     channel as holder of the buffer;
   - 0: the subscriber took it, and it will come back through the used ring;
   - anything else: the subscriber wrote what it was never given, so fault this channel only.
2. `room()`: is there grant left? If not, count a drop.
3. Prepare the descriptor, keep a private record of the offer, store `pack_offer(desc, seq)` with release,
   `held + 1`.

## Subscriber: `take_raw()` for latest
1. A relaxed load first, so that polling an empty mailbox keeps its cache line shared.
2. `exchange(0, acq_rel)`: if non-zero, adopt the descriptor into the ring's held set.
3. `Layout::buffer_of()` checks the range; `skipped()` comes from the sample number.

## Properties
- Every take returns the newest sample published before it; the publisher never waits; still zero copy.
- Costs one atomic swap per sample on each side: on one core, 30 ns per sample against 21 ns for queue delivery.
- Grant: `kGrant ≥ samples held at once + 1`.
- With a subscriber working 2 µs per sample, the sample it takes is 0.26 µs old (median); with a queue, 69 µs.

## Known imprecision and gap
- The comment at the top of
  [`memory/words.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/memory/words.hpp) says the two parties
  only swap the word; the publisher stores new offers with a plain release store.
- A subscriber can return the offered descriptor through its used ring without swapping the word. The publisher then
  forgets the offer. Only the forger is harmed; see [open issues](../open-issues.md), item 4.

## Evidence
- [`communication/channel_tx.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/channel_tx.hpp)
  (`offer_latest`, `withdraw_offer`),
  [`communication/subscriber.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/subscriber.hpp)
  (`take_raw`).
- Tests: `latest_a_slow_subscriber_gets_the_newest_sample`, `latest_offers_keep_coming_while_the_subscriber_holds_a_sample`,
  `latest_respects_the_grant_and_resumes_after_a_release`, `latest_and_queue_subscribers_share_one_publisher`,
  `threads_a_slow_latest_subscriber_always_ends_on_the_newest_sample`,
  `direct_a_corrupted_mailbox_cuts_off_only_that_channel`.

## Links
- child_of → [Protocols](README.md)
- related → [Returns and grant](returns-and-grant.md)
- extended_by → [Latest alternatives](latest-alternatives.md)
