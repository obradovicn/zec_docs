---
id: area-typed
type: structure
tags: [typed, idl]
---
# Typed samples and IDL

> **In one line:** a typed topic is a struct generated from an IDL (zidl). Every sample is one trivially copyable
> value at the start of a buffer, optionally followed by bounded variable parts, and readers reach those parts only
> through checked views.

## Key facts
- zidl turns `idl/*.zidl` into a C++ header containing:
  - structs whose layout is pinned by `static_assert`s;
  - a `validate()` per struct;
  - a topic struct that is also the Config, with its name, a type id and a worst-case buffer size.
- The type id (FNV-1a 64 over a canonical form of the type) is checked at join: a subscriber of another type is
  refused.
- Variable parts are offsets and counts relative to the sample, laid out by an arena behind the fixed part.
- Next step for the IDL, drafted in [`idl.html`](../../idl.html): a chain of six kinds of files, each with its owner
  (model, representation, channel, publishers and subscribers, transport, deployment), written in Lua and evaluated
  into a JSON IR, from which a tool derives Configs, views and reports. Cap'n Proto was evaluated and not chosen.

## Notes
| Note | Answers |
|---|---|
| [Typed topics](typed-topics.md) | What does a typed topic require, and how do typed publishers and subscribers work? |
| [zidl](zidl.md) | What does the IDL look like, what does it generate, and which rules does it enforce? |
| [Variable size](variable-size.md) | How are sequences and strings laid out, written, checked and read, and what do they cost? |
| [IDL options](idl-options.md) | Should the IDL be Cap'n Proto or another technology, and what about service descriptions? |

## Go deeper
- [`index.html`](../../index.html): the IDL section and use cases 6 to 8.
- [`zc_direct.html`](../../zc_direct.html): sections 7 (Typed samples) and 8 (IDL and topic naming).
- [`idl.html`](../../idl.html): the IDL chain, a draft, with a walkthrough of what is configured when for two
  applications.

## Links
- child_of → [Knowledge base](../README.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
