---
id: typed-topics
type: permanent
tags: [typed, api]
---
# Typed topics

> **In one line:** a topic struct names a sample type and carries the Config; `TypedPublisher` and `TypedSubscriber`
> wrap the raw ones, construct the value in place, and validate what arrives.

## A topic struct
`using Type`, `kName`, `kTypeId`, the Config members (`kSubscribers`, `kGrant`, `kWorking`, `kRing`, `kBufferSize`,
optionally `kIntegrity` …) and optionally `static bool validate(const Type&, const SampleView&)`. zidl generates it;
it can also be written by hand.

`TypedTopic<Topic>` checks once, at compile time:
- `Type` is trivially copyable and standard layout: no pointers, virtual functions or owning members (use `Seq`/`Str`
  for variable parts);
- `sizeof(Type) <= kBufferSize`, and `Type` is aligned at most to the cache line;
- the name follows the naming rules, and the type id is not 0.

## Publishing and taking
- `make_local_domain<Topic>()` creates a `LocalDomain` with the topic's name and type id.
- `TypedPublisher::loan()` value-initialises `Type` in the buffer and adds an `Arena` for the variable parts.
  `publish(loan)` publishes the fixed part plus everything the arena placed (`arena().used()` bytes).
- `TypedSubscriber::take()` returns a sample whose fixed part is read in place. It gives back, and counts in
  `rejected()`, every sample shorter than `Type` or failing `validate()`. `take_snapshot()` is the checked-copy path
  for a publisher of lower integrity.
- A subscriber whose type id differs from the publisher's is refused with `kTypeMismatch`.

## Evidence
- [`typed/typed.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/typed/typed.hpp)
- Tests: `typed_a_fixed_size_sample_is_read_in_place`, `typed_a_subscriber_of_another_type_is_refused`,
  `typed_malformed_samples_are_rejected_before_anyone_reads_them`. MVP `typed`.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [zidl](zidl.md)
- related → [Variable size](variable-size.md)
