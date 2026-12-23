---
id: kb-index
type: structure
tags: [index]
---
# zec_direct knowledge base

Zero-copy publish/subscribe between threads and processes of one Linux host, built so that a faulty, slow or
crashed subscriber cannot interfere with the publisher or with the other subscribers. Header-only C++17, no broker.

This knowledge base is the condensed memory of the design work: what the library is, why it is built that way,
what was measured, and what is still open. Read it top-down: this page, then one area, then only the notes you
need. The generated documentation next to it stays the reference for the API and the diagrams:
[`index.html`](../index.html) (use cases, API, comparison), [`zc_direct.html`](../zc_direct.html)
(design internals) and [`idl.html`](../idl.html) (the IDL chain).

## The picture in five lines
- One publisher and up to 32 subscribers per topic. The publisher lends a buffer from its own pool, the application
  writes the sample into it, and every subscriber reads that very buffer in place.
- Every shared word has one writer: the publisher writes its block and the pool, each subscriber only its own
  block. The one exception is the latest-delivery mailbox, a separate object per subscriber.
- A sample travels through a split ring per subscriber, delivered either as a **queue** (every sample, in order) or
  as **latest** (always the newest sample).
- A subscriber that breaks the protocol is cut off alone. One that hangs keeps its buffers until it is proven dead,
  and the pool is sized so that nobody runs short meanwhile.
- 180 ns request/response between two processes, 2.2× faster than iceoryx2 on the same cores.

## Areas
| Area | Read it to learn |
|---|---|
| [Architecture](architecture/README.md) | what the library is made of: units, shared objects, classes, rendezvous, slots |
| [Protocols](protocols/README.md) | how a sample moves, comes back and is replaced; how subscribers join and leave |
| [Freedom from interference](isolation/README.md) | which hazards are handled and how, where the edges are, and the rating |
| [Typed samples and IDL](typed/README.md) | the IDL layer: zidl, the generated Writers and Readers, representations, snapshots and checks, IDL options |
| [Performance](performance/README.md) | the numbers, the comparison with iceoryx2, and the design choices behind the speed |
| [Working on the project](project/README.md) | repository layout, build and tests, documentation generators, use cases, conventions |

Across all areas:
- [Glossary](glossary.md): slot, channel, grant, held, epoch, incarnation, offer and the other terms.
- [Decisions](decisions.md): every design decision in one line, with its reason.
- [Open issues](open-issues.md): known gaps and ideas, by priority.
- [FAQ](faq.md): the questions asked during the design work, answered briefly.

## Reading paths
- **Use it:** [use cases](project/use-cases.md) → the [Architecture area](architecture/README.md) →
  [`index.html`](../index.html).
- **Change it:** [units](architecture/units.md) → [components](architecture/components.md) → the protocol notes
  of the area → [build and test](project/build-and-test.md) → [documentation generators](project/docs-generators.md).
- **Assess it for safety:** [hazards](isolation/hazards.md) → [gaps](isolation/gaps.md) →
  [decisions](decisions.md) → [open issues](open-issues.md).
- **Compare it:** [results](performance/results.md) → [vs iceoryx2](performance/vs-iceoryx2.md).

## How the notes are built
- Four levels: this page → an area page per topic → notes (one mechanism, fact or decision each) → code, tests and the
  generated documentation.
- Every note opens with a one-line answer, then key facts, then details and evidence; stop reading when you know
  enough.
- Front matter: `id`, `type` (`structure` for index pages: this one, the area pages, the glossary, decisions, FAQ and
  open issues; `permanent` for notes) and `tags`. The `Links` section at the end is typed: `child_of` (its area),
  `related`, `extends` or `extended_by`, `questions`.
- Keep one topic per note. When the code changes, update the note that describes it, and its line in the area page if
  the one-line answer changed.
- The knowledge base lives in zec_docs, next to the generated pages. Links to code point to the zec_direct
  repository, <https://github.com/obradovicn/zc>, on `master`.

The notes describe zec_direct 0.1.0 (December 2026).
