---
id: project-layout
type: permanent
tags: [project, layout]
---
# Repository layout

> **In one line:** two repositories, checked out side by side. zec_direct: the library in `include/`, its tests
> mirrored in `tests/`, runnable programs in `examples/`, measurements in `bench/` and `analysis/`, the IDL tool in
> `tools/zidl/`. zec_docs: the generated documentation, its generators and this knowledge base.

## zec_direct (<https://github.com/obradovicn/zc>)
| Path | Contents |
|---|---|
| `include/zc/direct/` | the library, in eight units ([units](../architecture/units.md)); umbrella header `direct.hpp` |
| `include/zc/core/` | three small shared headers: `Mask`/`kNone`, `IndexRing`, the split-ring wire structs |
| `tools/zidl/` | `zidl.py` (the generator) and `test_zidl.py` |
| `idl/` | `demo.zidl` and its generated `demo.zidl.hpp` |
| `tests/` | `test_main.cpp` and `testing.hpp` (a minimal runner); `direct/<unit>/test_*.cpp`; `direct/support.hpp` (the `Small`/`Wide` configs, `pump()`, `send()`); `compile_fail/` |
| `examples/` | `thread_pubsub.cpp`, `process_pubsub.cpp` and `typed_pubsub.cpp`, which check their own claims; `mvp/`, one minimal program per use case |
| `bench/` | `bench_direct.cpp` (in one process), `bench_ipc.cpp` (between processes), `bench_floor.cpp` (one cache line), `run_bench_ipc.py`, `run_pingpong_vs_iceoryx2.sh` |
| `analysis/iceoryx2/` | the experiments that explain the gap to iceoryx2 |
| `.clang-format`, `CMakeLists.txt`, `README.md` | style, build, entry point |

## zec_docs (<https://github.com/obradovicn/zec_docs>, published at <https://obradovicn.github.io/zec_docs/>)
| Path | Contents |
|---|---|
| `index.html` + `guide/` | the main documentation and its generator; `guide/site.json` names the checkout and the repository that source links point to |
| `zc_direct.html` + `src/` | the design internals and their generator, with `bench_final.json` |
| `idl.html` + `idl/` | the IDL draft and its generator, the example it describes, and the prototype that computes its numbers |
| `kb/` | this knowledge base |
| `README.md` | what is where, and how to regenerate the pages |

## Links
- child_of → [Working on the project](README.md)
- related → [Units](../architecture/units.md)
