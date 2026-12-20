---
id: proto-publisher-stop
type: permanent
tags: [protocols, lifecycle, restart]
---
# Publisher stop and restart

> **In one line:** a stopping publisher marks every serving channel `kStopped`, so subscribers first take what it
> delivered and only then see `kPublisherGone`; a new publisher on the same objects is a new incarnation.

## Stop (`~Publisher`)
1. The header state becomes `kClosed`.
2. Each serving channel's status becomes `(epoch, kStopped)`, and every other channel's `(epoch, kClosed)`
   (release stores).
3. Sleeping subscribers are woken.

When a subscriber's `refresh()` sees `(epoch, kStopped)` from the same publisher incarnation while something delivered
still waits, it stays `kServing`. Once that is drained, it reports `kPublisherGone`.

**Why:** without the drain, a subscriber that found the ring empty could miss the last sample and then see the
closed status. `kPublisherGone` is final, so that sample was lost and polling loops hung. The last publish's avail
store precedes the destructor's status store, so acquiring `kStopped` also makes the sample visible.

## Restart
- Every `Publisher` constructed on a block bumps the header's incarnation and continues the slots' epochs. Subscribers
  of the previous incarnation see `kPublisherGone`.
- **Between processes** a restarted publisher creates a new `TopicServer` with new objects, and old subscribers keep
  their own mappings: safe.
- **In one process**, or with your own rendezvous on the same memory, a new publisher starts with every buffer free.
  Destroy the old subscriptions first, or buffers they still hold may be lent out again.
- Destroy a `Publisher` before its rendezvous: its destructor writes into the objects the rendezvous owns.

## Gap
A publisher killed without running its destructor leaves its channels serving. Subscribers learn of it only from
`TopicClient::publisher_alive()`, and one asleep in `wait_for()` wakes at its timeout.

## Evidence
- [`communication/publisher.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/publisher.hpp)
  (destructor),
  [`control/subscription.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/control/subscription.hpp)
  (`refresh`).
- Tests: `direct_samples_published_before_the_publisher_stops_are_still_taken`,
  `direct_a_publisher_restart_is_noticed_by_its_subscribers`,
  `threads_a_waiting_subscriber_notices_its_publisher_stopping`. MVP `publisher_restart`.

## Links
- child_of → [Protocols](README.md)
- related → [Membership](membership.md)
- related → [Gaps](../isolation/gaps.md)
