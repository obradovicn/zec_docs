---
id: area-typed
type: structure
tags: [typed, idl]
---
# Typed samples and IDL

> **In one line:** zidl reads a spec tree of Lua files, checks it, and generates the C++ of one deployment. The
> generated code is built from `zc::idl`, a layer that uses `zc::direct`'s public API as any application does.

## Key facts
<<<<<<< Updated upstream
- zidl turns `idl/*.zidl` into a C++ header containing:
  - structs whose layout is pinned by `static_assert`s;
  - a `validate()` per struct;
  - a topic struct that is also the Config, with its name, a type id and a worst-case buffer size.
- The type id (FNV-1a 64 over a canonical form of the type) is checked at join: a subscriber of another type is
  refused.
- Variable parts are offsets and counts relative to the sample, laid out by an arena behind the fixed part.
- Next step for the IDL, drafted in [`idl.html`](../../idl.html): a chain of five kinds of files, each with its owner
  (model, representation, interface, access profiles, deployment), written in Lua and evaluated into a JSON IR, from
  which a tool derives Configs, views and reports. Cap'n Proto was evaluated and not chosen.
=======
- The chain: spec tree → zidl (`check`, reports, `generate`) → `models.hpp`, `channels.hpp` and `<app>/io.hpp` →
  a `zc::idl::Writer` or `Reader` per end → a `TopicServer` and its `Publisher`, or a `TopicClient` and its
  `Subscriber`.
- The spec tree has five kinds of files: models, representations, transports, one `io.lua` per app, and deployments.
- Every model has a plain C representation. A list or a map keeps a count and room for its maximum, so a sample is
  one struct of fixed size. There is no arena.
- A representation of its own, such as columns, is read and written through generated views.
- The layer adds what a deployment states: a slot table of uids, history for subscribers that join later, a CRC, and
  per subscriber reads in place, whole or partial snapshots, and checks.
- Protobuf, SOME/IP, gRPC and UDP are placeholders: zidl checks them and generates no code for them.
- The layer uses only the library's public API. `include/zc/direct/` has seven units; `include/zc/idl/` sits above
  them.
>>>>>>> Stashed changes

## Notes
| Note | Answers |
|---|---|
| [zidl](zidl.md) | What is in a spec tree? What does zidl check, report and generate, and how does CMake run it? |
| [Writers and readers](writers-and-readers.md) | What does the generated code contain, and what do a Writer and a Reader add to zc::direct? |
| [Snapshots and checks](snapshots-and-checks.md) | How does a Reader take a sample, and what does it check before the application sees it? |
| [Representations](representations.md) | How are plain C and columns laid out, how is variable size handled, and what does it cost? |
| [IDL options](idl-options.md) | Why an IDL of our own? What is a placeholder? What lives in the layer, and what would need the library? |

## Go deeper
- [`idl.html`](../../idl.html): the IDL chain from model to deployment, with a walkthrough of two applications. Its
  numbers and generated code come from zidl, run on zec_direct's `examples/idl`.
- [`index.html`](../../index.html): the IDL section and use cases 6 to 8.
- [`zc_direct.html`](../../zc_direct.html): the sections on typed samples and the IDL.

## Links
- child_of → [Knowledge base](../README.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
- related → [Units](../architecture/units.md)
