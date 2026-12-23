---
id: project-use-cases
type: permanent
tags: [project, use-cases, examples]
---
# Use cases

> **In one line:** 19 use cases, each with a minimal program in zec_direct's `examples/mvp/` that ctest runs, and
> documented in [`index.html`](../../index.html) with a block diagram, a sequence diagram and the tests that prove it.

| # | Use case | Program | Shows |
|---|---|---|---|
| 1 | Threads of one process | `threads.cpp` | `LocalDomain`, loan → write → publish → take in place |
| 2 | Sleep until a sample arrives | `wait_for.cpp` | `Options::wakeups`, `wait_for()`, the futex |
| 3 | Separate processes | `processes.cpp` | `TopicServer`/`TopicClient`, read-only mappings |
| 4 | Always the newest sample | `latest.cpp` | latest delivery through the mailbox |
| 5 | Publish to some subscribers only | `addressed.cpp` | `publish(…, to)` with a slot mask; pinned slots |
| 6 | A slow or hung subscriber | `slow_subscriber.cpp` | the grant protects everybody else |
| 7 | A subscriber process crashes | `crash_recovery.cpp` | pidfd, proof of death, a successor in the slot |
| 8 | The publisher stops or restarts | `publisher_restart.cpp` | drain on stop, `kPublisherGone`, a new incarnation |
| 9 | Seal what was published | `sealed_publishing.cpp` | `kSealPublished`, a write after publish faults |
| 10 | Who may subscribe, and where | `access_control.cpp` | `TopicServer::Options::allow`, slots, refusals |
| 11 | Your own memory and rendezvous | `custom_rendezvous.cpp` | implementing `Rendezvous`, `attach`, `reset` |
| 12 | Typed samples from an IDL | `typed.cpp` | deployment `typed`: generated `Io`s; the ASIL B reader reads the ASIL B writer's plain C struct in place; type check at join |
| 13 | Variable-size samples | `variable_size.cpp` | deployment `variable_size`: plain C lists and a text, each with a count and room for its maximum; counts read once |
| 14 | A reader of higher integrity | `mixed_integrity.cpp` | deployment `mixed_integrity`: writer ASIL B, reader ASIL D, so zidl makes the reader take snapshots; the integrity gate |
| 15 | Copy only what you read | `partial_snapshot.cpp` | deployment `partial_snapshot`: PointCloud as columns; the ASIL B checker copies the header and the one column it reads of a QM writer's cloud, 4 192 of 49 664 bytes |
| 16 | Checks before the code sees a sample | `checks.cpp` | deployment `checks`: a CRC on the channel; the age, range and CRC checks keep four bad samples from the code and count them by reason; two of them are faults made through the Publisher under the Writer |
| 17 | A reader that starts late | `history.cpp` | deployment `history`: `history = 3`; a reader that starts after five changes gets 3, 4 and 5, then 6 |
| 18 | Only the processes of the slot table | `slot_table.cpp` | deployment `slot_table`: a reader under a uid that is not in the table is refused before it gets any memory; `Options::same_user` admits it |
| 19 | One program for every deployment | `deployments.cpp` | deployments `base` and `premium`: one source, built twice; the drive-mode ends are unconnected in base and connected in premium; a placeholder channel to the logger |

The library's use cases come first (1 to 11), then those of the IDL layer above it (12 to 19). Use cases 12 to 19
generate their deployments from the spec tree `examples/mvp/idl` (two model files, ten apps, nine deployments), so they
need Lua 5.4. Each forks: the reader runs in a child process, the writer in the parent. Use case 19 is one program
built for two deployments, `mvp_deployments_base` and `mvp_deployments_premium`. The guide's generator fails when a link
to a use case shows another use case's number.

## Links
- child_of → [Working on the project](README.md)
- related → [Documentation generators](docs-generators.md)
- related → [Writers and readers](../typed/writers-and-readers.md)
