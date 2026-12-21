---
id: arch-rendezvous
type: permanent
tags: [architecture, rendezvous, posix]
---
# Rendezvous

> **In one line:** a rendezvous owns a topic's objects, attaches each new subscriber incarnation to a free slot,
> and turns a subscriber's death into a proof; `LocalDomain` does it for threads, `TopicServer`/`TopicClient` for
> processes.

## Key facts
- Interface `Rendezvous<Cfg>`: `pending()` and `serve(pub)`. They run in the publisher's thread, from `loan()` and
  `collect()`, so the publisher never blocks on a subscriber.
- A rendezvous calls `Publisher::attach(slot, block, mailbox)`, which returns the epoch, and
  `Publisher::reset(proof)`.
- A publisher that publishes rarely must call `collect()` now and then, so that joins and leaves are served.

## LocalDomain (threads)
- Allocates the block and the pool page-aligned. `subscribe()` may be called from any thread. Each incarnation's
  objects are recycled once both sides have let go of them.
- A destroyed `Subscriber` is the proof of death (an unverified proof): in one process it can no longer touch the
  channel.

## TopicServer and TopicClient (processes, Linux)
1. The server binds the abstract UNIX socket `"\0zc" + topic` (sequenced packets, non-blocking).
2. The client creates its own sealed subscriber block and sends a `Hello` with it, as a read-only descriptor. The
   Hello holds magic, layout version, fingerprint, type id, and a slot or `kAnySlot`.
3. The server checks the Hello and the peer's credentials (`SO_PEERCRED`). By default it admits only its own
   effective user; `Options::allow` replaces that rule.
4. It picks the slot, maps the subscriber block read-only, creates the pair's mailbox, and attaches the incarnation.
5. It replies with a `Welcome` (status, slot, epoch), followed by the block and pool read-only and the mailbox
   read-write (`SCM_RIGHTS`).
6. It watches the client's pidfd, taken from `SO_PEERPIDFD` or else opened by pid. Once the client has exited, it
   resets the slot with a verified proof.

- Handshake results: `kOk`, `kBadName`, `kNoServer`, `kTimeout`, `kProtocol`, `kLayoutMismatch`, `kTypeMismatch`,
  `kDenied`, `kNoSlot`, `kBadObjects`.
- memfd names are `zc<topic>#block`, `#pool`, `#sub` and `#mailbox<slot>`. Every object is sealed against shrinking
  and growing, and every receiver checks the seals and the size before mapping.
- The server polls its socket on every 64th `pending()` call (`Options::poll_every`); a handshake times out after
  1 s.

## Your own rendezvous
Implement `Rendezvous<Cfg>`, construct the objects with `Layout`, and call `attach`/`reset`: for example for
hypervisor shared memory or another descriptor broker (MVP `custom_rendezvous`).

## Evidence
- [`rendezvous/`](https://github.com/obradovicn/zc/tree/master/include/zc/direct/rendezvous),
  [`posix/`](https://github.com/obradovicn/zc/tree/master/include/zc/direct/posix)
- Tests: `tests/direct/posix/test_posix.cpp`; MVPs `processes`, `crash_recovery`, `access_control`,
  `custom_rendezvous`.

## Links
- child_of → [Architecture](README.md)
- related → [Slots](slots.md)
- related → [Membership](../protocols/membership.md)
- questions → [Gaps](../isolation/gaps.md) (the server trusts the abstract socket name)
