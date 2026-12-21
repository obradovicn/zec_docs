---
id: typed-idl-options
type: permanent
tags: [typed, idl, decision, analysis]
---
# IDL options

> **In one line:** keep zidl's checks, and borrow ideas such as schema evolution and tooling from others. The current
> draft ([`idl.html`](../../idl.html)) describes a topic in five kinds of files (model, representation, interface,
> access profiles, deployment), written in Lua and evaluated into a JSON IR, from which our own generator derives the
> Configs and the code; recordings use CDR. Cap'n Proto does not fit.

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
