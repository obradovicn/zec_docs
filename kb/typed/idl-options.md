---
id: typed-idl-options
type: permanent
tags: [typed, idl, decision, analysis]
---
# IDL options

<<<<<<< Updated upstream
> **In one line:** keep zidl's checks, and borrow ideas such as schema evolution and tooling from others. The current
> draft ([`idl.html`](../../idl.html)) describes a topic in five kinds of files (model, representation, interface,
> access profiles, deployment), written in Lua and evaluated into a JSON IR, from which our own generator derives the
> Configs and the code; recordings use CDR. Cap'n Proto does not fit.
=======
> **In one line:** zec_direct has an IDL of its own: Lua files of five kinds, checked together by zidl, which
> generates C++ for `zc::idl`, a layer on the library's public API. Cap'n Proto does not fit. Protobuf, SOME/IP, gRPC
> and UDP are placeholders. What the IDL needs beyond the library lives in the layer, except a grant per slot.
>>>>>>> Stashed changes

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

<<<<<<< Updated upstream
## Recommendation
- **The chain, a draft:** what the data means (model) apart from how it is laid out (representation), interfaces of
  events and fields, an access profile per piece of code, and a deployment per vehicle variant: each file written by
  whoever knows its contents, every derived number computed. [`idl.html`](../../idl.html) walks through two
  applications, with a prototype that computes every number it shows.
- **Front end:** Lua 5.4 in a sandbox; the JSON IR is the contract the checker and the generators read. An OMG IDL 4
  subset (bounded sequences and strings only) stays an option as a second front end that writes the same IR.
- **Service description:** interfaces, profiles and deployments replace hand-written Config values; the deployment
  yields the slot table, so that slot collisions fail at generation time (see [slots](../architecture/slots.md)).
- **Generator:** our own, with backends for C++ now and C and Rust later, keeping zidl's checks: layout
  `static_assert`s, `validate()`, worst-case buffer sizes and type ids.
- **Logging:** CDR (XCDR2), which MCAP records as `omgidl` and existing viewers can read.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [zidl](zidl.md)
- related → [Variable size](variable-size.md)
=======
## The design
- **Five kinds of files**, each written by whoever knows its contents: model, representation, transport, publishers
  and subscribers (`apps/<app>/io.lua`), deployment ([zidl](zidl.md)). Every derived number is computed.
- **Representations.** Every model has plain C, which zidl generates: the fields in name order, each aligned to its
  size; a list and a map keep a count and room for their maximum. Every model also has `protobuf` and `someip`, as
  placeholders. A representation of its own is named `<Model>.<name>` and checked against the model
  ([representations](representations.md)).
- **Channels.** A channel is one named stream: one model, in one representation, on one transport. Its name is any
  string (`lidar_driver/front/points`, `log:lidar_driver/front/points`). zidl derives the C++ name and, on
  zec_direct, the topic, and refuses two names that become the same. On zec_direct, `history = N` keeps the last N
  samples for subscribers that join later, and `crc = true` adds a CRC-32C.
- **Transports.** The kind decides what a channel may carry: `zec_direct` (plain C or a representation of its own,
  read in place; option `seal`), `someip` (`someip`), `grpc` (`protobuf`), `udp` (`protobuf` or `someip`). Plain C
  never goes over a network.
- **Publishers.** A publisher names one channel or several; all carry the same model. It writes the whole sample and
  declares no write set (decision 18). At most one of its channels is on zec_direct, because a Writer writes one
  buffer. zidl generates no conversion to the other channels. `working` (default 1) gives `kWorking`; `rate` is for
  the reports.
- **Subscribers.** Only `channel` is required. Defaults: `delivery = "latest"`, `hold = 1`, `backlog = 1` (queue
  only), `wake = false`, no validation, every field read, and `snapshot` derived from the integrities.
  `validation` groups `max_age` (needs one time field in the model), `range` (the model's limits) and `crc` (needs
  `crc = true` on the channel). A sample that fails is not given to the code and is counted, per reason.
- **Deployments.** A process runs the app of its name, with an integrity and a uid. An end whose channel the
  deployment does not declare stays unconnected there and is reported; a channel name that no deployment declares is
  an error. A zec_direct channel may state room (`slots`, `grant`, `working`); the Config follows the room. `pool`
  only with `overcommit = true`.
- **Lower integrity.** A subscriber above its publisher's integrity takes snapshots unless it states
  `snapshot = false`; zidl then requires a transport that seals ([snapshots and checks](snapshots-and-checks.md)).
- **Tool.** One Lua 5.4 program evaluates the files in sandboxes, checks them, and writes the code and the reports.
  There is no intermediate JSON: one language serves the files and the tool. CMake finds Lua 5.4, or builds it.
- **Generator.** C++ only. It keeps every sample checkable: layout `static_assert`s, a generated `check()` per
  subscriber, worst-case buffer sizes, and ids checked at join.
- **Logging.** A channel in `protobuf` on a transport to the data logger, such as `log:lidar_driver/front/points` in
  `examples/idl`. It is a placeholder too.

## Placeholders
- zidl checks a placeholder channel: its model, its name, and its representation against what the transport's kind
  carries. The reports list it.
- zidl generates no encoder, no schema and no sender for it, and computes no message size. In `channels.hpp` it has
  `kName`, `kTransport` and `kRepr` only.
- An end with no `zec_direct` channel in a deployment is an unconnected end
  ([writers and readers](writers-and-readers.md)).

## In the layer, not in the library
The library knows nothing of the IDL. What the IDL needs beyond the library's public API, `zc::idl` adds where it can.

| Need | In `zc::idl` | Limit |
|---|---|---|
| Slots by identity | The Writer's `allow` callback admits only the uids of the slot table; each generated Reader asks for its slot. | The callback cannot see which slot a client asks for. |
| History for later subscribers | The Writer keeps private copies of the last N samples and republishes them to the slot of a new subscriber. | One loan more (`kWorking` is `working + 1`); the pool does not grow. |
| Partial snapshots | The Reader takes the sample in place, copies the header and the columns it reads, gives the buffer back, and checks the copy. | Its `zero_copy_integrity` is the publisher's level; no CRC check. |
| A grant per slot | Not done: one grant, the largest a subscriber needs, for all slots. | Needs a library change, see below. |

Why the layer cannot give each slot its own grant:
- with latest delivery, the library replaces an untaken offer inside `publish()`;
- `held(slot)` cannot tell a pending offer from a taken sample;
- to leave a slot out of the `to` mask would withhold the newest sample from a latest subscriber, which breaks latest
  delivery.

## Open
- For when the placeholders get code: stable protobuf field numbers (name order renumbers fields when a model gains
  one); SOME/IP ids per channel (stated on the channel, or taken from a catalogue); where conversions between
  representations run (the publisher's thread, a thread of its own, or a gateway).
- The open items of the IDL layer are in [open issues](../open-issues.md), items 12 to 16.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [zidl](zidl.md)
- related → [Representations](representations.md)
- related → [Writers and readers](writers-and-readers.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
>>>>>>> Stashed changes
