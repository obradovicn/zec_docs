---
id: area-architecture
type: structure
tags: [architecture]
---
# Architecture

> **In one line:** four shared-memory objects, each written by one party, driven by a `Publisher` and a `Subscriber`
> that are thin facades over small single-purpose classes, and connected by a rendezvous for threads or for
> processes.

## Key facts
- Seven units under `include/zc/direct/` (common, posix, config, memory, control, communication, rendezvous); a unit
  includes only the units below it. The IDL layer, `include/zc/idl/`, sits above them and uses only the library's
  public API.
- Four shared objects: the publisher's block, the pool, one block per subscriber incarnation, and one mailbox per
  subscriber. Each is written by one party; the mailbox is the one shared by two.
- Between processes every object is a sealed memfd, and a party receives write access only to what it writes.
- Everything about a topic is fixed at compile time by its Config; `Traits<Cfg>` checks the rules.
- A subscriber's slot is the index of its part of the publisher's block; the rendezvous picks the lowest free one unless it is pinned.

## Notes
| Note | Answers |
|---|---|
| [Units](units.md) | Which folders exist, which may include which, and where does the IDL layer sit? |
| [Shared objects](shared-objects.md) | What lives in shared memory, who writes it, who reads it? |
| [Components](components.md) | Which classes own which facts, and how do they cooperate? |
| [Rendezvous](rendezvous.md) | How do publisher and subscribers find each other, in one process and across processes? |
| [Slots](slots.md) | What is a slot for, who chooses it, and when should it be pinned? |
| [Config and names](config-and-names.md) | What does a Config contain, which rules hold, and how are topics named? |

## Go deeper
- [`index.html`](../../index.html): sections Concepts and API reference.
- [`zc_direct.html`](../../zc_direct.html): sections 2 (Architecture), 4 (Bookkeeping) and 11 (Files).

## Links
- child_of → [Knowledge base](../README.md)
- related → [Protocols](../protocols/README.md)
