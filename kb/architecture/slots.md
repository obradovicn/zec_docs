---
id: arch-slots
type: permanent
tags: [architecture, slots, decision]
---
# Slots

> **In one line:** a slot is the index of a subscriber's channel in the publisher's block. The library needs it;
> the application usually does not, because both rendezvous give the lowest free slot unless one is pinned.

## What uses the slot
- **The `Subscriber` object reads its part of the publisher's block, `channel[slot]`:**
  - the descriptors and the avail ring, for both deliveries (latest delivery's mailbox holds only a descriptor
    index);
  - the status word;
  - the futex word for `wait_for()`;
  - the loss counters;
  - the sample numbers behind long gaps.
- **What the subscriber writes never needs the slot:** its own block and its mailbox are separate objects, which the
  publisher linked to the slot at `attach()`.
- **The publisher** addresses subscribers by slot: `publish(loan, size, to)` takes a mask of slots. It also uses the
  slot for `stats(slot)`, `held(slot)` and `ProofOfDeath{slot, epoch}`.

## Choosing a slot
| Rendezvous | Any free slot | Pinned | Slot taken |
|---|---|---|---|
| `TopicClient` | default: `Options::slot = kAnySlot`; read it back with `client.slot()` | `Options::slot = n` | `kNoSlot` |
| `LocalDomain` | `subscribe(options)` | `subscribe(slot, options)` | `kSlotBusy` |

- In `LocalDomain`, both forms claim a slot through the same atomic flag, so a pinned and an any-slot subscriber can
  never share one; a subscriber refused for want of a free slot reports `slot() == kSlots`. `TopicServer` picks slots
  in the publisher's thread, so its choices cannot race.
- Pin a slot only when the publisher addresses subscribers by slot. Uniqueness then belongs to the system
  configuration, like fixed port numbers: each subscriber knows only its own number.
- Pinning does not protect a slot: the server does not bind slots to credentials (see slot squatting in
  [gaps](../isolation/gaps.md)).

## The real gap: identity
With any-slot subscribers, a publisher process cannot learn who got which slot: `TopicServer` reports only
`clients()`, a count. Two ways to close the gap:
- **Report identity.** The rendezvous reports `(slot, credentials)` on join and leave and offers a lookup.
  Addressing then uses identities, and slots can be reserved per identity, which also stops slot squatting.
- **Generate the slot table.** A service description declares the consumers, and the generator assigns their slots.
  Collisions then fail the build instead of the run.

<<<<<<< Updated upstream
A separate shared-memory object per channel would make the index unnecessary. It would cost up to 32 more objects
=======
The IDL layer does the second: zidl gives each subscriber of a channel its slot (`kSlot`), and the generated Writer
admits only the uids of the slot table. It cannot stop an admitted uid from asking for another slot, because
`TopicServer`'s `allow` callback does not see the slot asked for
([writers and readers](../typed/writers-and-readers.md)).

A separate shared-memory object per slot would make the index unnecessary. It would cost up to 32 more objects
>>>>>>> Stashed changes
per topic and would hide little, because every subscriber maps the whole pool anyway.

## Evidence
- [`rendezvous/local_domain.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/rendezvous/local_domain.hpp)
  (`subscribe`, `incarnation`),
  [`rendezvous/topic_server.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/rendezvous/topic_server.hpp)
  (`pick_slot`).
- Tests: `direct_a_subscriber_without_a_slot_gets_the_lowest_free_one`,
  `threads_subscribers_asking_for_any_slot_at_once_get_distinct_slots`,
  `direct_a_second_subscriber_for_a_taken_slot_is_refused`.

## Links
- child_of → [Architecture](README.md)
- related → [Rendezvous](rendezvous.md)
- extends → [Open issues](../open-issues.md) (items 8, 9 and 13)
