---
id: proto-membership
type: permanent
tags: [protocols, membership, epochs, recovery]
---
# Membership: join, leave, fault, reset

> **In one line:** a rendezvous attaches fresh objects to a free slot and hands out an epoch; the subscriber quotes
> the epoch to join and to leave. A slot comes back at once on leave or fault, and only with a proof of death when
> its subscriber merely hangs.

## A slot's phases (`ChannelPhase`, mirrored in the channel's status word)
`kClosed` (nobody attached) → `kOpen` (attached, waiting to join) → `kServing` (samples flow) → `kClosed` again on
leave or reset; or `kFaulted` (cut off for breaking the protocol); or `kStopped` (the publisher stopped while serving).

## Join
1. The rendezvous calls `Publisher::attach(slot, block, mailbox)`. It checks the slot is free and both objects'
   tags, then `Membership::open()` gives the slot a new epoch. The status word becomes `(epoch, kOpen)`.
2. The subscriber learns the epoch: from the `Welcome` between processes, from the `LocalDomain` registration
   between threads. It stores `join_epoch` (release) in its own block, together with the delivery it asks for and
   whether it may sleep.
3. On its next `collect()` or `loan()` the publisher admits it: the status word becomes `(epoch, kServing)` and the
   slot's bit is set in `serving()`.

A subscriber created before its publisher simply waits: it meets the publisher once the header says ready.

## Leave, fault, reset
- **Leave:** `leave()` or the destructor, deferred until every `Sample` is released. The subscriber stores
  `leave_epoch`, and the publisher closes the slot and takes back everything the channel held.
- **Fault:** the subscriber breaks the protocol, for example with a forged return, an impossible index or a mailbox
  value it was never given. The publisher cuts that channel off at once and takes its buffers back; only the
  offender can be harmed.
- **Reset:** a subscriber that neither leaves nor breaks the protocol keeps its grant. Its slot is reset only with
  `ProofOfDeath{slot, epoch}` for the current epoch. The proof comes from `from_pidfd()` (the process has exited,
  verified by the pidfd) or `unverified()` (`LocalDomain`, once the `Subscriber` object is destroyed). A late proof
  for an earlier epoch is ignored.
- Every incarnation brings new objects, so a returning zombie writes only into its own abandoned objects.

## A subscriber's states (`SubscriberState`)
`kJoining` → `kServing` → one of `kRevoked` (closed or cut off), `kPublisherGone` (stopped and drained, or
restarted), `kBroken` (the publisher posted something impossible), `kLeft`. `kRefused` means it could not join:
`refusal()` says `kSlotBusy`, `kBadObjects` or `kTypeMismatch` (`kNotReady` is reserved). Only `kJoining` and
`kServing` can change; `refresh()` re-reads the words.

## Evidence
- [`control/membership.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/control/membership.hpp),
  [`control/subscription.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/control/subscription.hpp),
  [`control/proof_of_death.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/control/proof_of_death.hpp),
  [`control/subscriber_state.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/control/subscriber_state.hpp).
- Tests: `membership_serves_a_slot_only_after_the_subscriber_quotes_the_epoch`,
  `direct_leave_returns_everything_and_frees_the_slot`, `direct_reset_needs_a_proof_for_the_current_incarnation`,
  `direct_a_stale_incarnation_cannot_disturb_its_successor`,
  `direct_a_forged_return_cuts_off_only_the_offender_and_frees_what_it_held`,
  `posix_a_killed_subscriber_process_is_reset_by_a_verified_proof`.

## Links
- child_of → [Protocols](README.md)
- related → [Rendezvous](../architecture/rendezvous.md)
- related → [Hazards](../isolation/hazards.md)
