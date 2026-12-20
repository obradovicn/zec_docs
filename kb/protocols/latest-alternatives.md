---
id: proto-latest-alternatives
type: permanent
tags: [protocols, latest, decision, analysis]
---
# Latest alternatives: why a mailbox and not a grant-1 ring

> **In one line:** a ring with a grant of 1 would keep the *first* sample published after the subscriber made room,
> where the mailbox keeps the *newest*. The difference is that the mailbox lets the publisher take back an offer
> nobody has taken yet, which a ring cannot do.

## The same scenarios, both with a grant of 1
| Scenario | Mailbox | Ring, grant 1 |
|---|---|---|
| 10 samples published, then one take | #10 | #1; #2 to #10 dropped |
| Subscriber at 100 Hz (take, 2 ms of work, release), publisher at 1 kHz | ≤ 1 ms old | about 7.5 ms old: the sample posted after the release waits for the next cycle |
| Subscriber holds #1 while #2 to #6 are published, then takes | nothing until #7 (with a grant ≥ 2: #6 at once) | nothing until #7 (with a grant of 2: #2, stale) |
| Subscriber that releases, then waits for the next sample at once | fresh | fresh |

The ring gives "the first sample after your previous one came back"; the mailbox gives "the newest sample before your
take". They agree only for subscribers that wait right after releasing.

## Why a ring cannot be adjusted
- Replacing an untaken sample needs the publisher and the subscriber to agree, without waiting for each other, on
  who gets the offered buffer: the subscriber taking it, or the publisher withdrawing it.
- That is a two-party agreement, and it needs an atomic read-modify-write such as `exchange`. Words that each side
  only reads or writes cannot settle it (Herlihy's consensus hierarchy).
- A ring has only such words (avail written by the publisher, used by the subscriber), so posting cannot be undone.
- Variants fail on the same point:
  - Overwriting the posted entry: the publisher cannot tell which buffer was taken, so it must keep both.
  - A larger grant, with `take()` skipping to the newest: fresh only while the subscriber takes within
    (grant − held) publish periods.
  - Making the publisher wait for the subscriber: breaks "the publisher never waits".

## The options
| | Mailbox (now) | Ring, grant 1 | Ring + request | Four-slot (Simpson 1990) |
|---|---|---|---|---|
| Sample taken | newest before the take | first after the release | first after the request | newest before the take |
| `take()` returns at once | yes | yes | no: waits for the next publish | yes |
| Hold one sample while the next is offered | with a grant ≥ 2 | no | no | no, one at a time |
| Buffers per subscriber | held + 1 | 1 | 1 | up to 4 |
| Words written by both sides | 1, in its own object | 0 | 0 | 0 |

- **Ring + request:** the subscriber asks in its own block, and the publisher posts only then.
- **Four-slot:** every control word has one writer, and both sides need a full memory fence, about the cost of today's
  swap. Three-buffer variants, such as triple buffering, need an atomic swap again.

## Decision
Keep the mailbox: it gives the newest sample at the lowest buffer cost, and its shared word is contained. It is an
object of its own per subscriber, the publisher checks every value it reads back, and a bad value cuts off only that
channel. A grant-1 queue already exists (`kGrant = 1`, queue delivery). Offering it per subscriber would need a
per-channel grant. If the one-writer rule must hold without exception, the four-slot mechanism is the replacement
that keeps the semantics.

## Links
- child_of → [Protocols](README.md)
- extends → [Latest delivery](latest-delivery.md)
- related → [Open issues](../open-issues.md) (items 10 and 11)
