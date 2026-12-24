---
id: typed-zidl
type: permanent
tags: [typed, idl, tooling]
---
# zidl

> **In one line:** zidl, a Lua 5.4 program in zec_direct's `tools/zidl/`, evaluates every spec file under a root,
> checks them together, writes reports for reviewers, and generates the C++ of one deployment.

## The spec tree (see [`examples/idl`](https://github.com/obradovicn/zc/tree/master/examples/idl))
| Kind | Where, by convention | Who writes it | Example |
|---|---|---|---|
| model | `idl/` | the interface owner | `model "Vec3" { x = q.Length, y = q.Length, z = q.Length }` |
| representation | `idl/` | the performance team, only where plain C is not the layout wanted | `repr "PointCloud.columns" { fields = { ... }, hot = { ... }, cold = { ... } }` |
| transport | `platform/` | the platform team | `transport "shm" { kind = "zec_direct" }` |
| publishers and subscribers | `apps/<app>/io.lua` | each application team | `app "ground_filter"`, `subscriber "ground_input" { channel = "lidar_driver/front/points", read = { ... } }` |
| deployment | `deploy/` | the integrator | `channel "lidar_driver/front/points" { model = "PointCloud", repr = "columns", transport = "shm" }`, `process "ground_filter" { integrity = "B", uid = 1202 }` |

- The kinds of a field: `integer`, `real`, `time`, `text`, `enum`, `bool`, `optional`, `list`, `map`, and other
  models. A field states its limits: a range, a precision, a unit, a maximum.
- Every `.lua` file under the root is a spec file. Each runs in a sandbox of its own, with no access to the operating
  system; zidl stops a spec that runs too long. `import` returns what another file returns, so Lua serves as a macro
  language.
- A channel is one model, in one representation, on one transport, declared in a deployment. Its name is any string.
- A process runs the app of its name, with an integrity and a uid.

## Commands
`lua tools/zidl/zidl.lua <root> <command>`, with a Lua 5.4:

| Command | Writes |
|---|---|
| `check` | every finding, with the file and line to change; exit code 1 when there is one |
| `generate <deployment> <outdir>` | `models.hpp`, `channels.hpp` and `<app>/io.hpp` |
| `show <deployment> <file>` | one generated file, to stdout |
| `sizing <deployment>` | per channel: the publisher, each slot and how it takes a sample, the Config and the pool |
| `flow <deployment> <channel>` | who reads each field, at which integrity |
| `layout <representation>` | where every byte goes, the type id and the layout id |
| `cost <representation> <list>` | the cache lines each subscriber loads, for columns, chunks of 16 and packed structs |
| `impact <root before>` | what a change does to every deployment: ids, Config, subscribers that join or leave |
| `facts <deployment>` | the numbers the documentation quotes, as JSON |

## What it checks
- **Names.** Deployment, app, end, model, field and enum value names are valid C++ names. A channel's topic is its
  name, lower-cased, with each run of characters other than `[a-z0-9_]` replaced by `/`. The topic must pass the
  library's rules, and no two channels may get the same topic or the same C++ name.
- **Representations.** A representation encodes every field of its model, in an encoding that holds the field's
  range and meets its precision, with a capacity of at least the field's maximum. A list of records takes `columns`,
  whose `order` names each column once; a map takes `sorted_columns`; a list of plain values cannot be laid out yet.
  `hot` and `cold` name each field once. Step by step:
  [How to write a representation](../../idl.html#repr-howto).
- **Channels.** A transport carries only what its kind carries. A `zec_direct` channel carries plain C or a
  representation of its own. A channel has one publishing process.
- **Ends.** A publisher end writes at most one `zec_direct` channel. A subscriber that reads in place below its
  publisher's integrity needs a transport that seals. A CRC check needs a channel with a CRC, and an age check a
  model with one time field.
- **Room.** `slots`, `grant` and `working` stated on a channel are at least what its ends need; at most 32 slots;
  `pool` only with `overcommit = true`.
- **Processes.** A process runs an app of its name, at an integrity of `QM`, `A`, `B`, `C` or `D`. No two processes
  share a uid.

## What it generates
- `models.hpp`: every model as a plain C struct, with `static_assert`s on its size, alignment and offsets
  ([representations](representations.md)).
- `channels.hpp`: one struct per channel, in the deployment's namespace. On `zec_direct` it is the channel's
  Config, with what `zc::idl` needs. On a placeholder it has `kName`, `kTransport` and `kRepr` only.
- `<app>/io.hpp`: per process, the views, a setup per subscriber, and `class Io`
  ([writers and readers](writers-and-readers.md)).
- Two ids: the type id is FNV-1a 64 over the model (fields, kinds, units and limits); the layout id also covers the
  layout. A channel's `kTypeId` is its layout id, which the library checks at join.
- The output is the same in every run.

## Build
- `cmake/zidl.cmake` finds Lua 5.4: `ZC_LUA` names it; else CMake looks for `lua5.4`, `lua54` or `lua` and keeps it
  only if it is 5.4. Else it downloads lua-5.4.7 from lua.org, checks its SHA-256, and builds `zc_lua`
  (`ZC_FETCH_LUA`, on in a top-level build).
- `zc_idl_generate(<target> ROOT <dir> DEPLOYMENT <name>)` generates the deployment into
  `${CMAKE_CURRENT_BINARY_DIR}/<target>`. `<target>` is an INTERFACE library with that include directory; it links
  `zc::idl`, and the headers are built before anything that links it.
- Without Lua 5.4 the library still builds; the IDL's tests and examples are skipped.

## Evidence
- [`tools/zidl/`](https://github.com/obradovicn/zc/tree/master/tools/zidl): `zidl.lua` (the commands), `dsl.lua`
  (the sandboxes), `check.lua`, `report.lua`, `cpp.lua`, `util.lua`;
  [`cmake/zidl.cmake`](https://github.com/obradovicn/zc/blob/master/cmake/zidl.cmake).
- Tests: [`tools/zidl/test_zidl.lua`](https://github.com/obradovicn/zc/blob/master/tools/zidl/test_zidl.lua), 38
  tests (ctest `zidl_tests`): the example's numbers, the generated code, impact, and a catalogue of mistakes that
  zidl must name at the line to change.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [Writers and readers](writers-and-readers.md)
- related → [Representations](representations.md)
- related → [IDL options](idl-options.md)
- related → [Config and names](../architecture/config-and-names.md)
