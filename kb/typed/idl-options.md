---
id: typed-idl-options
type: permanent
tags: [typed, idl, decision, analysis]
---
# IDL options

> **In one line:** keep zidl, and borrow ideas such as schema evolution and tooling from others. For the next step,
> describe types in an OMG IDL 4 subset, services and deployments in YAML, generate C++ (later C and Rust) with our own
> generator, and log in CDR. Cap'n Proto does not fit.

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
- **Types:** a subset of OMG IDL 4 with bounded sequences and strings only. It is standard, has tools, and maps to
  plain structs.
- **Services and deployment:** YAML. It holds topics, Config values, integrity, and publishers and subscribers. It
  could also hold the slot table, so that slot collisions fail at generation time (see
  [slots](../architecture/slots.md)).
- **Generator:** our own, with backends for C++ now and C and Rust later, keeping zidl's checks: layout
  `static_assert`s, `validate()`, worst-case buffer sizes and type ids.
- **Logging:** CDR, which MCAP records as `omgidl` and existing viewers can read.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [zidl](zidl.md)
- related → [Variable size](variable-size.md)
