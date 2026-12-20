---
id: arch-units
type: permanent
tags: [architecture, units]
---
# Units

> **In one line:** the sources are split into eight folders by the question they answer, and a unit may include
> only the units listed in its row, so there are no cycles.

| Unit | Question it answers | May include | Main classes |
|---|---|---|---|
| common | What does every other unit need? | nothing | `OnMisuse`, `MisuseLog`, `IntrusiveList`, hashing, attributes |
| posix | Which operating-system calls are used? | common | `Fd`, `Mapping` (memfd), futex, `PageMemory`, socket helpers |
| config | What is a topic configured with? | common | `Traits`, `Delivery`, `Integrity`, topic names |
| memory | What lives in shared memory, and who writes it? | common, config | `Layout`, the words (status, mailbox), `Arena` |
| control | Who is joined, in which state? | common, config, memory | `Membership`, `Subscription`, `SubscriberState`, `Rendezvous`, `ProofOfDeath` |
| communication | How does a sample move? | common, posix, config, memory, control | `Publisher`, `Subscriber`, `BufferLedger`, `ChannelTx`, `TxRing`, `RxRing`, `WakeProtocol` |
| rendezvous | How do the two sides find each other? | communication, control, memory, posix | `LocalDomain`, `TopicServer`, `TopicClient`, `Handshake` |
| typed | How do samples get a schema? | communication, rendezvous (local), memory | `TypedTopic`, `TypedPublisher`, `TypedSubscriber` |

## Details
- `include/zc/core/` holds three small headers shared beyond `zc::direct`: `Mask`/`kNone`, `IndexRing`, and the split-ring
  wire structs (`Desc`, `Avail`, `Used`).
- The umbrella header is
  [`zc/direct/direct.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/direct.hpp). Public namespaces:
  `zc::direct`, and `zc::direct::posix` for the process rendezvous and the memfd helpers.
- Tests mirror the units: `tests/direct/<unit>/test_*.cpp`.
- Why this split: each question has exactly one place to look, and reviewing a unit needs only the units below it.
  The split moved code without changing behaviour; a test pins the shared-memory layout byte for byte.

## Evidence
- [`include/zc/direct/`](https://github.com/obradovicn/zc/tree/master/include/zc/direct),
  [`tests/direct/`](https://github.com/obradovicn/zc/tree/master/tests/direct)
- Layout pin:
  [`tests/direct/memory/test_layout.cpp`](https://github.com/obradovicn/zc/blob/master/tests/direct/memory/test_layout.cpp)

## Links
- child_of → [Architecture](README.md)
- related → [Components](components.md)
- related → [Repository layout](../project/layout.md)
