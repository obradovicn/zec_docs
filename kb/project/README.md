---
id: area-project
type: structure
tags: [project, howto]
---
# Working on the project

> **In one line:** two repositories side by side. zec_direct is a header-only CMake project whose ctest runs the unit
> and process tests, the IDL's tests and the examples; zec_docs holds three Python generators that build the HTML
> documentation from a zec_direct checkout, and this knowledge base.

## Key facts
- C++17, Linux; GCC 13.3 and clang 18 are used. Own code compiles warning-free with
  `-Wall -Wextra -Wpedantic -Wshadow -Wconversion`.
- ctest has 27 entries: the library's test binary, zidl's tests, the IDL layer's test binary, a compile-fail check,
  2 examples, 20 entries for the 19 use cases (one program is built for two deployments), and the IDL's example.
- zidl needs Lua 5.4: CMake finds it or builds it. Without it, the IDL's tests and examples are skipped.
- Sanitizers: `-DZC_SANITIZE=address|thread`. ThreadSanitizer on this kernel needs address randomisation turned off
  (`setarch -R`).
- After changing code that the documentation shows, regenerate the pages in zec_docs; `--check` fails while a page
  is stale. ctest does not check the documentation.

## Notes
| Note | Answers |
|---|---|
| [Repository layout](layout.md) | What is where, in which of the two repositories? |
| [Build and test](build-and-test.md) | How to build, test, run sanitizers and filter tests? |
| [Documentation generators](docs-generators.md) | How are the three HTML pages built and checked, and what makes them fail? |
| [Use cases](use-cases.md) | Which use cases are documented, with which program and which tests? |
| [Conventions](conventions.md) | Formatting, commits, tests, documentation and benchmarking rules |

## Links
- child_of → [Knowledge base](../README.md)
