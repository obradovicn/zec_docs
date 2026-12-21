---
id: project-use-cases
type: permanent
tags: [project, use-cases, examples]
---
# Use cases

> **In one line:** 14 use cases, each with a minimal program in zec_direct's `examples/mvp/` that ctest runs, and
> documented in [`index.html`](../../index.html) with a block diagram, a sequence diagram and the tests that prove it.

| # | Use case | Program | Shows |
|---|---|---|---|
| 1 | Threads of one process | `threads.cpp` | `LocalDomain`, loan → write → publish → take in place |
| 2 | Sleep until a sample arrives | `wait_for.cpp` | `Options::wakeups`, `wait_for()`, the futex |
| 3 | Separate processes | `processes.cpp` | `TopicServer`/`TopicClient`, read-only mappings |
| 4 | Always the newest sample | `latest.cpp` | latest delivery through the mailbox |
| 5 | Publish to some subscribers only | `addressed.cpp` | `publish(…, to)` with a slot mask; pinned slots |
| 6 | Typed samples from an IDL | `typed.cpp` | zidl topic, `TypedPublisher`/`TypedSubscriber`, type check at join |
| 7 | Variable-size samples | `variable_size.cpp` | arena, `Seq`/`Str`, checked views |
| 8 | A reader of higher integrity | `mixed_integrity.cpp` | the integrity gate and snapshots |
| 9 | A slow or hung subscriber | `slow_subscriber.cpp` | the grant protects everybody else |
| 10 | A subscriber process crashes | `crash_recovery.cpp` | pidfd, proof of death, a successor in the slot |
| 11 | The publisher stops or restarts | `publisher_restart.cpp` | drain on stop, `kPublisherGone`, a new incarnation |
| 12 | Seal what was published | `sealed_publishing.cpp` | `kSealPublished`, a write after publish faults |
| 13 | Who may subscribe, and where | `access_control.cpp` | `TopicServer::Options::allow`, slots, refusals |
| 14 | Your own memory and rendezvous | `custom_rendezvous.cpp` | implementing `Rendezvous`, `attach`, `reset` |

## Links
- child_of → [Working on the project](README.md)
- related → [Documentation generators](docs-generators.md)
