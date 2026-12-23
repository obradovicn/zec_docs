---
id: kb-glossary
type: structure
tags: [index, glossary]
---
# Glossary

> **In one line:** the words the code and the notes use, each with the note that explains it.

| Term | Meaning | More |
|---|---|---|
| Topic | One publisher, its pool and up to 32 subscriber slots, named like `/chassis/wheel_speed`. | [config and names](architecture/config-and-names.md) |
| Config | A struct of `static constexpr` members that fixes everything about a topic at compile time; checked by `Traits<Cfg>`. | [config and names](architecture/config-and-names.md) |
| Slot | The index of a subscriber's channel in the publisher's block, and its bit in every mask. | [slots](architecture/slots.md) |
| Channel | The per-slot part of the publisher's block: status word, wake word, loss counters, descriptor table, avail ring, sequence side table. | [shared objects](architecture/shared-objects.md) |
| Incarnation | One subscription in a slot, from attach to close. Each brings fresh objects. | [membership](protocols/membership.md) |
| Epoch | The number of a slot's incarnation, quoted by the subscriber to join and to leave. | [membership](protocols/membership.md) |
| Grant (`kGrant`) | The most buffers one subscriber may hold at once. | [returns and grant](protocols/returns-and-grant.md) |
| Held | The publisher's count of a channel's buffers that are out: posted, offered, taken, or returned but not yet collected. | [returns and grant](protocols/returns-and-grant.md) |
| Working (`kWorking`) | The loans the publishing application may hold at once. | [misuse and loans](protocols/misuse-and-loans.md) |
| Isolation minimum | `kSubscribers × kGrant + kWorking` buffers: with this pool the publisher always finds a free buffer. | [returns and grant](protocols/returns-and-grant.md) |
| Loan | A buffer lent to the publishing application: move-only, checked by its generation, consumed by `publish()`. | [misuse and loans](protocols/misuse-and-loans.md) |
| Sample | A buffer a subscriber took: move-only; gives the buffer back when destroyed. | [returns and grant](protocols/returns-and-grant.md) |
| Descriptor | `{addr, len, flags, tag}` in the channel's table; `tag` is the number of samples skipped before it. | [queue delivery](protocols/queue-delivery.md) |
| Avail ring / used ring | The two directions of a channel: posted descriptors (publisher writes) and returns (subscriber writes). | [queue delivery](protocols/queue-delivery.md) |
| Offer | Latest delivery: a prepared descriptor announced through the mailbox word `(seq << 16) \| desc`. | [latest delivery](protocols/latest-delivery.md) |
| Superseded | An offer the publisher replaced before the subscriber took it. | [latest delivery](protocols/latest-delivery.md) |
| Dropped | A sample not delivered to a subscriber because its grant was full. | [returns and grant](protocols/returns-and-grant.md) |
| Reap, collect | The publisher reading a used ring and freeing what came back. | [returns and grant](protocols/returns-and-grant.md) |
| `kReapBatch` | `min(kGrant, 8)`: `loan()` takes a channel's returns back only when this many are out. | [design for speed](performance/design-for-speed.md) |
| Proof of death | `ProofOfDeath{slot, epoch}`: a readable pidfd (processes) or a destroyed `Subscriber` (threads); the only way to reset a hung slot. | [membership](protocols/membership.md) |
| Rendezvous | What brings a publisher and its subscribers together: `LocalDomain`, `TopicServer`/`TopicClient`, or your own. | [rendezvous](architecture/rendezvous.md) |
| Integrity | `kQM < kA < kB < kC < kD`: what a publisher declares, and what a subscriber needs to read in place. | [integrity gate](isolation/integrity-gate.md) |
| Integrity gate | Below the level it needs, a subscriber may read only checked private copies. | [integrity gate](isolation/integrity-gate.md) |
| Sealed publishing | `kSealPublished`: a published buffer becomes read-only for the publisher too. | [integrity gate](isolation/integrity-gate.md) |
| Misuse | API misuse is refused and counted (`OnMisuse::kCount`) or trapped (`kTrap`), never executed. | [misuse and loans](protocols/misuse-and-loans.md) |
| zidl | The IDL compiler, a Lua 5.4 program: it checks a spec tree and generates the C++ of one deployment. | [zidl](typed/zidl.md) |
| Channel | In the IDL: one named stream of one model, in one representation, on one transport. On zec_direct it is a topic. | [IDL options](typed/idl-options.md) |
| Representation | How a model is laid out: plain C, which every model has, or one of its own, such as columns. | [representations](typed/representations.md) |
| Writer, Reader | The `zc::idl` classes that generated code uses for an end: a `TopicServer` with its `Publisher`, and a `TopicClient` with its `Subscriber`. | [writers and readers](typed/writers-and-readers.md) |
| Layout id | FNV-1a 64 over a model's type id and its layout; a generated channel gives it to the library as the type id checked at join. | [representations](typed/representations.md) |
| Partial snapshot | A Reader's private copy of the header and of only the columns it reads, checked before use. | [snapshots and checks](typed/snapshots-and-checks.md) |
| Placeholder | A representation (protobuf, SOME/IP) or a transport (gRPC, UDP, SOME/IP) that zidl checks but generates no code for. | [IDL options](typed/idl-options.md) |

## Links
- child_of → [Knowledge base](README.md)
