---
id: typed-idl-options
type: permanent
tags: [typed, idl, decision, analysis]
---
# IDL options

> **In one line:** keep zidl's checks, and borrow ideas such as schema evolution and tooling from others. The current
> draft ([`idl.html`](../../idl.html)) describes topics in six kinds of files (model, representation, channel,
> publishers and subscribers, transport, deployment), written in Lua and evaluated into a JSON IR, from which our own
> generator derives the Configs and the code; recordings use CDR. Cap'n Proto does not fit.

## Cap'n Proto as the IDL (evaluated, not chosen)
- Its readers assume a message that does not change while it is read; here a faulty publisher can still write it,
  which is the validate-then-use hazard (ZC-03).
- No bounded lists or strings, so no worst-case buffer size and no compile-time isolation rule.
- Its builder may fall back to `malloc` when a segment is full; the data path must not allocate.
- It uses exceptions, and it brings a large code base into the safety case.
- Worth borrowing: schema evolution rules, and its tooling.

## Requirements for an IDL plus a service description
- Generate the publish and subscribe code and the plain data structures (C/C++).
- Optionally generate serialisation, for logging.
- Describe services: topics, their properties, who publishes and who subscribes.

## Candidates compared
zidl, ROS 2 `.msg`, Protocol Buffers with nanopb, COVESA IFEX, Franca IDL (no activity since 2023), AUTOSAR ARXML,
and C++ reflection.

## Recommendation
- **The chain** (a draft; [`idl.html`](../../idl.html) walks through two applications, with a prototype that
  computes every number it shows). Each file is written by whoever knows its contents; every derived number is
  computed.

  | Kind | Who writes it | States | Example |
  |---|---|---|---|
  | model | interface owner | what each field means, its limits | `record "PointCloud"` |
  | representation | performance team | how it is laid out | `repr "PointCloud.columns"` |
  | channel | interface owner | what flows: the record, event or field, the representation, the rate | `channel "lidar.points"` |
  | publishers and subscribers | each application team, in `apps/<app>/io.lua` | what the code publishes and subscribes to | `publisher "scan_writer"`, `subscriber "ground_input"` |
  | transport | platform team | how channels are carried | `transport "shm_sealed" { seal = true }` |
  | deployment | integrator | topics, processes, integrity, uids, connections | `topic "/lidar_front/points"`, `process "ground_filter"` |

- **Names.**
  - A **channel** is a kind of stream (`lidar.points`). The name is used as written; a dot groups the channels of
    one device. There is no interface layer: a Lua function in the deployment makes the topics of each device.
  - A **topic** is one channel at one place on one transport (`/lidar_front/points`), as in the library.
  - A **publisher** or a **subscriber** is one end in the code. A process **connects** each end to a topic.
  - A **slot** is the library's part of a topic for one subscriber (`Layout::Slot`).
- **Publishers and subscribers.**
  - A publisher writes the whole sample and declares no write set; that every field is written is its concern
    (decision 18). Its `working` (default 1) gives `kWorking`.
  - A subscriber states `delivery`, `hold`, `backlog`, `wake` and `max_age`. Its `read` is optional: without it,
    the view has every field and a snapshot copies the whole sample.
- **Room** is stated on the topic, because it depends on one topic in one deployment. `slots`, `grant`, `working`
  and `history` are optional absolute capacities, checked as needs ≤ room; the Config follows the room, so a
  subscriber that joins a free slot changes no Config. Ring, pool and buffer size stay derived. `pool` is allowed
  only with `overcommit = true`. `history` defaults to 1 for a field and 0 for an event.
- **Transport.** It holds only what many topics share: the mechanism (`kind`) and `seal` (`kSealPublished`).
  Later: the rendezvous address (abstract sockets are per network namespace), start-up timeouts, huge pages, and
  prefaulted or locked memory.
- **Lower integrity:** a subscriber above its publisher's integrity takes snapshots unless its connection states
  `snapshot = false`. Reading in place then needs a topic on a transport that seals (such as `shm_sealed`), and the
  checker enforces it.
- **Front end:** Lua 5.4 in a sandbox; the JSON IR is the contract the checker and the generators read. An OMG IDL 4
  subset (bounded sequences and strings only) stays an option as a second front end that writes the same IR.
- **Service description:** channels, publishers, subscribers and deployments replace hand-written Config values; the
  deployment yields the slot table, so that slot collisions fail at generation time (see
  [slots](../architecture/slots.md)).
- **Generator:** our own, with backends for C++ now and C and Rust later, keeping zidl's checks: layout
  `static_assert`s, `validate()`, worst-case buffer sizes and type ids.
- **Logging:** CDR (XCDR2), which MCAP records as `omgidl` and existing viewers can read.

## Library changes the chain needs
- Slots by identity: the server assigns the slot from the peer's uid, from a table loaded at start-up.
- Partial snapshots: copy and validate the header, then copy only the columns in `read`.
- A grant per slot, and history for subscribers that join late.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [zidl](zidl.md)
- related → [Variable size](variable-size.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
