---
id: area-protocols
type: structure
tags: [protocols]
---
# Protocols

> **In one line:** a sample moves through a per-subscriber split ring, written by the publisher one way and by the
> subscriber the other way. Latest delivery swaps the avail ring for a revocable mailbox word, and an epoch handshake
> decides who is served.

## Key facts
- Queue delivery: the publisher writes a descriptor and bumps the avail index; the subscriber takes it, reads the
  buffer in place, and returns the descriptor through its own used ring.
- Latest delivery: the publisher offers the newest sample through the mailbox and withdraws an untaken offer when the
  next one comes; returns still use the used ring.
- The grant bounds what one subscriber can hold; with the pool at the isolation minimum, the publisher never runs out
  and never waits.
- Joining is an epoch handshake. Leaving and faults return everything at once; a hung slot is reset only with a
  proof of death.
- A stopping publisher lets subscribers drain what it delivered before they see it gone.

## Notes
| Note | Answers |
|---|---|
| [Queue delivery](queue-delivery.md) | How does a posted sample reach the subscriber, and how is loss counted? |
| [Returns and grant](returns-and-grant.md) | How do buffers come back, when does the publisher collect them, and what does the grant count? |
| [Latest delivery](latest-delivery.md) | What is in the mailbox, and how do offer, withdraw and take work? |
| [Latest alternatives](latest-alternatives.md) | Could latest delivery do without the mailbox, for example with a grant-1 ring? |
| [Membership](membership.md) | How do subscribers join, leave, fail and get reset, and through which states? |
| [Wake-ups](wakeups.md) | How does `wait_for()` sleep without ever making the publisher wait? |
| [Publisher stop](publisher-stop.md) | What happens when the publisher stops or restarts? |
| [Misuse and loans](misuse-and-loans.md) | How are loans checked, what counts as misuse, and why is the loan's pointer not trusted? |

## Go deeper
- [`zc_direct.html`](../../zc_direct.html), sections 3 (Protocols), 4 (Bookkeeping) and 5 (Slow subscribers).
- [`index.html`](../../index.html), the sequence diagrams of use cases 1, 2, 4, 9 and 11.

## Links
- child_of → [Knowledge base](../README.md)
- related → [Architecture](../architecture/README.md)
