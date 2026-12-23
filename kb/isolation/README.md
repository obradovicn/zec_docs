---
id: area-isolation
type: structure
tags: [isolation, ffi, safety]
---
# Freedom from interference

> **In one line:** on the data path, a faulty subscriber can harm only itself; the edges are the process rendezvous,
> which trusts a socket name, and the objects, which are sealed against resizing but not yet against writing.

## Key facts
- The goal comes from ISO 26262-6 Annex D, which sorts interference into three classes: memory; timing and
  execution; and exchange of information.
- No subscriber process can write anything that another party reads unchecked; the exception is its own mailbox,
  whose values the publisher checks.
- A protocol breaker is cut off alone, and a hung subscriber keeps only its own grant. A crashed one is reset by a
  verified pidfd proof.
- A reader that needs more integrity than its publisher declares reads only checked private copies.
- Rating: 8 out of 10 overall; freedom from interference 6, held back by the process rendezvous.

## Notes
| Note | Answers |
|---|---|
| [Hazards](hazards.md) | Which interference hazards are handled, by what, and which tests prove it? |
| [Integrity gate](integrity-gate.md) | What may a subscriber read in place, and when only through a checked copy? What does sealing add? |
| [Gaps](gaps.md) | Where does isolation end today, and what would close each gap? |
| [Rating](rating.md) | How good is the design, the usability and the performance, and why not higher? |

## Go deeper
- [`zc_direct.html`](../../zc_direct.html), section 9 (Freedom from interference: traceability), including the limits.
- [`index.html`](../../index.html), the Limits section and use cases 6 to 10 and 14.

## Links
- child_of → [Knowledge base](../README.md)
- related → [Open issues](../open-issues.md)
