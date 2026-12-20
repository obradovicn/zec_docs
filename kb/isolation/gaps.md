---
id: iso-gaps
type: permanent
tags: [isolation, limits, risks]
---
# Gaps

> **In one line:** isolation holds on the data path against faults; it does not yet hold against a deliberately
> malicious local process, and a few recovery cases depend on the application.

## Against malicious local processes
- **Objects are not write-sealed.** Subscribers map the publisher's objects through read-only descriptors, which
  stops faults. A malicious process can still reopen a received object through `/proc/self/fd`, writable, and change
  the pool under everybody.
  - Fix: `F_SEAL_FUTURE_WRITE` (Linux 5.1), added after the owner has mapped the object and checked by every
    receiver. A probe confirmed that the owner keeps writing, and that reopening for writing then fails.
- **The rendezvous trusts the abstract socket name.** Probing it from another local process found:
  - **Takeover.** Any process can bind the name while it is free. In the probe a stranger held it 0.3 to 0.4 ms
    after the publisher died; the returning subscriber read about 1800 forged samples, and the restarted publisher
    could not serve its topic.
  - **Connection flood.** Connections are accepted, and kept for up to 1 s, before their credentials are checked,
    and they are served from `loan()`. A process that only opened connections made `loan()` take 6 to 20 ms instead
    of under 0.08 ms (10 to 51 ms when it closed them); the publisher held up to 10 000 descriptors.
  - **Slot squatting.** A process allowed to subscribe can take every free slot; later subscribers get `kNoSlot`.
  - Fixes: listed in [open issues](../open-issues.md), item 2. Until then, use an access rule and keep untrusted
    processes in another network namespace.
- **No confidentiality between subscribers of a topic:** each maps the whole pool, so addressing is routing, not
  access control.

## Recovery depends on the application
- A subscriber that breaks the protocol is cut off at once with everything it held: samples it is still reading may
  be reused under it. Only subscribers that keep to the protocol are never harmed.
- A publisher that dies without destroying its `Publisher` leaves its channels serving.
  → [publisher stop](../protocols/publisher-stop.md)
- Restarting a publisher on the same memory starts with every buffer free; destroy the old subscriptions first.
- Without `SO_PEERPIDFD` (Linux 6.5), the server opens the pidfd by pid. A client that dies during its handshake can
  then be confused with a new process that got its pid; at worst its slot is reset late, never wrongly.
- The declared integrity is a claim. Between threads, read-only mappings cannot be enforced: the guarantees are
  those of the protocol, not of the MMU.

## Links
- child_of → [Freedom from interference](README.md)
- related → [Hazards](hazards.md)
- related → [Open issues](../open-issues.md)
- questions → [Rendezvous](../architecture/rendezvous.md)
