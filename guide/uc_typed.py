"""Use cases 6 to 8: typed samples (IDL types, variable-size parts, readers of higher integrity)."""
from diagrams import arrow, block, group, lit, note, part, step

GROUP = "Typed samples"

# ------------------------------------------------------------------ 6. typed

typed_blocks = {
    "w": 940, "h": 400,
    "groups": [
        group("build", "build time", 4, 4, 932, 120, "build",
              "Run once, when the IDL changes; ctest checks that the generated header is current."),
        group("run", "run time: one process", 4, 140, 932, 256, "process", "Publisher and subscriber threads."),
    ],
    "blocks": [
        block("zidl_src", "demo.zidl", 20, 36, 200, 70, "build",
              "The types and topics, in zidl: plain structs of fixed-size fields, enums with an underlying type, "
              "bounded sequences and strings; a topic names its type and its Config.", ["mvp:idl", "doc:zidl"],
              sub="types · topics"),
        block("zidl_gen", "tools/zidl/zidl.py", 320, 36, 200, 70, "build",
              "Checks the IDL (no <code>bool</code>, no pointers, bounded everything) and computes the layout.",
              ["doc:zidl.lang"], sub="checks · layout"),
        block("zidl_hpp", "demo.zidl.hpp", 620, 36, 300, 70, "build",
              "The struct with <code>static_assert</code>s on size, alignment and every offset; "
              "<code>validate()</code>; the topic struct with name, type id and Config.",
              ["doc:zidl.struct", "doc:zidl.topic"], sub="WheelSpeed · validate() · WheelSpeedTopic"),
        block("tpub", "TypedPublisher<Topic>", 20, 170, 220, 90, "lib",
              "Wraps a raw publisher: a typed loan is a <code>WheelSpeed{}</code> constructed in the loaned buffer.",
              ["api:zd::TypedPublisher", "lib:typed.loan"], sub="WheelSpeed{} in the loan"),
        block("rpub", "Publisher<Topic>", 20, 290, 220, 86, "lib",
              "The raw publisher; the topic struct is its Config.", ["api:zd::Publisher"], sub="type id in the header"),
        block("pool", "Pool", 360, 170, 220, 90, "pubmem", "One <code>WheelSpeed</code> at the start of each buffer.",
              ["api:zd::Layout::Pool"], sub="a WheelSpeed per buffer"),
        block("pblock", "PublisherBlock", 360, 290, 220, 86, "pubmem",
              "The header carries the type id, which subscribers check before they join.", ["lib:layout.objects"],
              sub="header: type id"),
        block("tsub", "TypedSubscriber<Topic>", 700, 170, 220, 90, "lib",
              "Wraps a raw subscriber: checks size and <code>validate()</code> before it hands out a sample.",
              ["api:zd::TypedSubscriber", "lib:typed.take"], sub="size · validate()"),
        block("rsub", "Subscriber<Topic>", 700, 290, 220, 86, "lib",
              "The raw subscriber expects the topic's type id.", ["api:zd::Subscriber"], sub="expects the type id"),
    ],
    "arrows": [
        arrow("f_in", "zidl_src", "zidl_gen", "flow", "input", "The generator reads the IDL.", ["doc:zidl.lang"]),
        arrow("f_gen", "zidl_gen", "zidl_hpp", "flow", "generates", "And writes the header.", ["doc:zidl.struct"]),
        arrow("f_pub", "zidl_hpp", "tpub", "flow", "Topic", "The topic struct is the template argument.",
              ["mvp:aliases"], fs="b", fp=0.15, ts="t"),
        arrow("f_sub", "zidl_hpp", "tsub", "flow", "Topic", "On both sides.", ["mvp:aliases"], fs="b", fp=0.8, ts="t"),
        arrow("a_tcall", "tpub", "rpub", "call", "loan · publish", "The typed layer calls the raw one.",
              ["lib:typed.publish"]),
        arrow("a_twrite", "tpub", "pool", "write", "fields in place", "Fields are written through the loan.",
              ["mvp:publish"]),
        arrow("a_tid", "rpub", "pblock", "write", "type id", "Written into the header at start.",
              ["lib:publisher.ctor"]),
        arrow("a_tcheck", "pblock", "rsub", "read", "type id checked", "Another type is refused.",
              ["lib:subscription.meet"]),
        arrow("a_tread", "pool", "tsub", "read", "const WheelSpeed&", "The publisher's struct, in place.",
              ["mvp:take"]),
        arrow("a_ttake", "tsub", "rsub", "call", "take()", "The typed take wraps the raw one.", ["lib:typed.take"]),
    ],
}

TYPED = {
    "id": "typed", "group": GROUP, "title": "Typed samples from an IDL",
    "lead": "Types and topics are described in zidl; the generated plain struct is constructed in the loaned buffer "
            "and read in place.",
    "when": "<p>Several programs exchange structured data and must agree on its layout, its name and its "
            "configuration, checked by the compiler rather than by convention.</p>",
    "guarantees": [
        "The sample is a plain struct read in place: no serialization, no copy.",
        "Its layout is pinned: the generated header does not compile if a compiler lays the struct out differently.",
        "A subscriber that expects another type is refused before it reads anything.",
        "Every field type accepts every byte pattern (there is no <code>bool</code>; enums are checked by "
        "<code>validate()</code>), so a sample from a faulty publisher can be wrong but never undefined behaviour.",
    ],
    "body": """
<p>Types and topics are described in a small IDL and <code>tools/zidl/zidl.py</code> generates a header from it (see
the section on zidl). A topic struct such as <code>WheelSpeedTopic</code> is at once the Config and the description of
the samples: {{API:zd::make_local_domain|make_local_domain}}, {{API:zd::TypedPublisher}} and
{{API:zd::TypedSubscriber}} take it as their template argument.</p>
<p>The typed layer is thin. A typed loan constructs the struct in the loaned buffer; a typed sample casts the buffer
back after checking its size and running the generated <code>validate()</code>. The raw {{API:zd::Publisher}} and
{{API:zd::Subscriber}} underneath do everything else, so all that is said about them holds here.</p>""",
    "mvp": "examples/mvp/typed.cpp",
    "snippets": {
        "idl": {"path": "idl/demo.zidl", "start": lit("// Fixed size: 32 bytes, read in place."),
                "end": lit("u32 counter;"), "plus": 1, "title": "idl/demo.zidl: WheelSpeed"},
        "idl_topic": {"path": "idl/demo.zidl", "start": lit("topic WheelSpeedTopic : WheelSpeed {"), "block": True,
                      "title": "idl/demo.zidl: WheelSpeedTopic"},
        "validate": {"path": "idl/demo.zidl.hpp", "start": lit("inline bool validate(const WheelSpeed &v"),
                     "block": True, "title": "generated: validate(WheelSpeed)"},
        "aliases": {"start": lit("using Topic = demo::WheelSpeedTopic;"), "end": lit("using RawSub = zd::Subscriber<Topic>;"),
                    "title": "the topic from the IDL"},
        "setup": {"start": lit("zd::LocalDomain<Topic> domain = zd::make_local_domain<Topic>();"),
                  "end": lit("zd::TypedSubscriber<Topic> sub(raw_sub);"), "title": "typed publisher and subscriber"},
        "publish": {"start": lit("zd::TypedPublisher<Topic>::Loan loan = pub.loan();"),
                    "end": lit("(void)pub.publish(std::move(loan));"), "title": "a typed loan"},
        "take": {"start": lit("auto sample = sub.take();"), "end": lit("const demo::WheelSpeed &speed = **sample;"),
                 "title": "a typed sample, in place"},
    },
    "blocks": typed_blocks,
    "seq": {
        "parts": [part("idl", "zidl (build)"), part("tp", "TypedPublisher"), part("rp", "Publisher"),
                  part("mem", "pool · block"), part("rs", "Subscriber"), part("ts", "TypedSubscriber")],
        "steps": [
            step("idl", "idl", "zidl.py demo.zidl",
                 "Generates the plain struct with <code>static_assert</code>s pinning its size, alignment and every "
                 "field offset; a <code>validate()</code> for enum values and variable parts; and "
                 "<code>WheelSpeedTopic</code>: name, a type id derived from the type's canonical form, and the "
                 "Config.", ["mvp:idl", "mvp:idl_topic", "doc:zidl.struct", "doc:zidl.topic"],
                 ["zidl_src", "zidl_gen", "zidl_hpp", "f_in", "f_gen"]),
            step("tp", "rp", "make_local_domain<Topic>()",
                 "The domain takes the topic's name and type id. <code>TypedTopic</code> checks the topic's rules at "
                 "compile time: trivially copyable, standard layout, fits the buffer, valid name, non-zero type id.",
                 ["mvp:setup", "lib:typed.topic"], ["tpub", "rpub", "f_pub", "f_sub"]),
            step("rp", "mem", "header.type_id = kTypeId", "The publisher writes the type id into its header.",
                 ["lib:publisher.ctor"], ["rpub", "pblock", "a_tid"]),
            step("rs", "mem", "meet: same type id?",
                 "A subscriber that expects a type id (the domain's, by default) checks the header before it joins; "
                 "another type is refused with <code>Refusal::kTypeMismatch</code>. Between processes the server "
                 "compares the type ids in the handshake too, when both sides name one.", ["lib:subscription.meet"],
                 ["rsub", "pblock", "a_tcheck"]),
            step("tp", "rp", "loan()",
                 "A typed loan is a raw loan with a <code>WheelSpeed{}</code> value-initialised in it (placement new), "
                 "and an arena behind it for variable parts.", ["mvp:publish", "lib:typed.loan"],
                 ["tpub", "rpub", "a_tcall"]),
            step("tp", "mem", "loan->speed_mps[0] = 12.5f", "Fields are written in place, through "
                 "<code>operator-&gt;</code>.", ["mvp:publish"], ["tpub", "pool", "a_twrite"]),
            step("tp", "rp", "publish(loan): 32 bytes",
                 "The size is what the arena used: here <code>sizeof(WheelSpeed)</code>.", ["lib:typed.publish"],
                 ["tpub", "rpub", "a_tcall"]),
            step("ts", "rs", "take()", "", ["mvp:take", "lib:typed.take"], ["tsub", "rsub", "a_ttake"]),
            step("ts", "ts", "size ≥ 32? validate()?",
                 "A sample smaller than the type, or one whose enum holds an unknown value, is given back at once and "
                 "counted in <code>rejected()</code>; the application never sees it.", ["mvp:validate", "lib:typed.take"],
                 ["tsub"]),
            step("mem", "ts", "const WheelSpeed& in place", "<code>**sample</code> is the publisher's struct, in the pool.",
                 ["mvp:take"], ["pool", "tsub", "a_tread"]),
        ],
    },
    "api": ["zd::TypedTopic", "zd::make_local_domain", "zd::TypedPublisher", "zd::TypedPublisher::Loan",
            "zd::TypedSubscriber", "zd::TypedSubscriber::Sample", "zd::TypedSubscriber::rejected", "zd::Refusal"],
    "tests": ["typed_a_fixed_size_sample_is_read_in_place", "typed_a_subscriber_of_another_type_is_refused",
              "direct_a_subscriber_refuses_a_publisher_of_another_type",
              "typed_malformed_samples_are_rejected_before_anyone_reads_them"],
    "pitfalls": [
        "Regenerate the header after changing the IDL; ctest checks that <code>idl/demo.zidl.hpp</code> is current "
        "(<code>zidl_generated_header_is_current</code>).",
        "The typed wrappers hold references to the raw publisher and subscriber: keep those alive.",
    ],
}

# ------------------------------------------------------------------ 7. variable_size

var_blocks = {
    "w": 940, "h": 370,
    "groups": [
        group("buf", "one loaned buffer: kBufferSize = 49 600 bytes", 4, 112, 932, 124, "memory",
              "zidl sized the buffer for the fixed part plus every bound: 4096 points, 16 detections, 64 bytes of "
              "text.", ["mvp:idl"], lb=True),
    ],
    "blocks": [
        block("tpub", "TypedPublisher::Loan", 20, 14, 230, 70, "lib",
              "Constructs <code>PointCloud{}</code> at the start of the buffer.", ["lib:typed.loan"],
              sub="the fixed part"),
        block("arena", "Arena", 300, 14, 300, 70, "lib",
              "A bump allocator over the loaned buffer: it places variable parts behind the fixed part and sets the "
              "fields that describe them. It never allocates memory and never frees.",
              ["api:zd::Arena", "lib:arena.allocate"], sub="allocate() · assign() · used()"),
        block("fixed", "PointCloud: 48 B", 20, 142, 230, 76, "pubmem",
              "The fixed part. <code>points</code> and <code>source</code> are <code>{offset, count}</code> pairs, "
              "relative to the start of the sample: never pointers.", ["mvp:idl", "lib:arena.seq"],
              sub="points{48, 1000} · source{12048, 10}"),
        block("points", "points: 1000 × Vec3", 262, 142, 330, 76, "pubmem", "12 000 bytes, aligned for Vec3.",
              ["mvp:fill"], sub="offset 48"),
        block("source", "source", 604, 142, 110, 76, "pubmem", "Ten bytes of UTF-8, no terminator.",
              ["mvp:fill"], sub="10 B"),
        block("free", "not published", 726, 142, 194, 76, "spare",
              "The rest of the buffer. The sample's size is <code>arena().used()</code>, so this is not part of it.",
              ["lib:typed.publish"], sub="size = used() = 12 058"),
        block("tsub", "TypedSubscriber", 20, 284, 230, 66, "lib",
              "<code>validate()</code> has checked every field before the application sees the sample.",
              ["lib:typed.take", "mvp:validate"], sub="validated sample"),
        block("view", "SampleView", 300, 284, 300, 66, "lib",
              "Checked access: every <code>view()</code> reads the field once and checks offset, alignment and count "
              "against the sample's size.", ["api:zd::SampleView", "lib:arena.view"], sub="view() · text()"),
    ],
    "arrows": [
        arrow("a_fixed", "tpub", "fixed", "write", "fields", "Plain fields are written directly.", ["mvp:fill"]),
        arrow("a_alloc", "arena", "points", "write", "allocate(points, 1000)",
              "Sets <code>points = {48, 1000}</code> and returns where to write them.", ["lib:arena.allocate"],
              fs="b", fp=0.4, ts="t"),
        arrow("a_assign", "arena", "source", "write", "assign(source, …)", "Allocates and copies the text.",
              ["mvp:fill"], fs="b", fp=0.92, ts="t"),
        arrow("a_view", "tsub", "view", "call", "view(…)", "The application asks the view for a field.", ["mvp:read"]),
        arrow("a_vp", "points", "view", "read", "Span<Vec3>", "Or <code>nullopt</code> when the field is malformed.",
              ["lib:arena.view"], fs="b", fp=0.78, ts="t", tp=0.62),
        arrow("a_vs", "source", "view", "read", "string_view", "Or <code>nullopt</code>.", ["mvp:read"],
              fs="b", fp=0.3, ts="t", tp=0.92),
    ],
}

VARIABLE_SIZE = {
    "id": "variable_size", "group": GROUP, "title": "Variable-size samples",
    "lead": "Sequences and strings follow the fixed part inside the same buffer, described by offsets; the "
            "subscriber reaches them only through checked views.",
    "when": "<p>Samples vary in size, such as point clouds, object lists and names, but must still be read in place "
            "and must not let a faulty publisher make a reader step outside the buffer.</p>",
    "guarantees": [
        "Variable parts are offsets and counts relative to the sample, never pointers: a sample means the same in "
        "every process's mapping.",
        "A reader never steps outside the sample. Every access goes through <code>SampleView</code>, which reads the "
        "field once per call and checks its offset, alignment and count against the sample, so even a field that a "
        "faulty publisher changes after validation cannot lead outside.",
        "The arena allocates no memory: it lays parts out inside the loaned buffer, and fails cleanly when they do "
        "not fit.",
        "Only the used part of the buffer is published.",
    ],
    "body": """
<p>A sample type may contain {{API:zd::Seq|Seq&lt;T&gt;}} and {{API:zd::Str|Str}} fields: an offset and a count,
relative to the start of the sample. In the IDL they are <code>sequence&lt;T, N&gt;</code> and
<code>string&lt;N&gt;</code> with a bound <code>N</code>, and zidl sizes the topic's buffer for the fixed part plus
every bound.</p>
<p>The publisher fills them through the loan's {{API:zd::Arena}}, a bump allocator over the loaned buffer. The
subscriber reaches them through the sample's {{API:zd::SampleView}}, which hands out a {{API:zd::Span}} or a
<code>std::string_view</code> only after it has checked the field against the sample.</p>""",
    "mvp": "examples/mvp/variable_size.cpp",
    "snippets": {
        "idl": {"path": "idl/demo.zidl", "start": lit("// Variable size: the points and the source name follow"),
                "end": lit("string<64> source;"), "plus": 1, "title": "idl/demo.zidl: PointCloud"},
        "validate": {"path": "idl/demo.zidl.hpp", "start": lit("inline bool validate(const PointCloud &v"),
                     "block": True, "title": "generated: validate(PointCloud)"},
        "fill": {"start": lit("auto loan = pub.loan();"), "end": lit("(void)pub.publish(std::move(loan));"),
                 "title": "filling the variable parts"},
        "read": {"start": lit("auto cloud = sub.take();"), "end": lit("if (!points || points->empty() || !source)"),
                 "title": "reading them through checked views"},
    },
    "blocks": var_blocks,
    "seq": {
        "parts": [part("app", "publisher app"), part("loan", "Loan · Arena"), part("buf", "buffer"),
                  part("tsub", "TypedSubscriber"), part("view", "SampleView")],
        "steps": [
            step("app", "loan", "pub.loan()",
                 "<code>PointCloud{}</code> is constructed at the start of the buffer; the arena starts right behind "
                 "it, at <code>sizeof(PointCloud)</code> = 48.", ["mvp:fill", "lib:typed.loan"],
                 ["tpub", "fixed", "a_fixed"]),
            step("app", "loan", "arena().allocate(points, 1000)",
                 "Rounds up to the alignment of <code>Vec3</code>, checks that 1000 elements fit, sets "
                 "<code>points = {48, 1000}</code> and returns where to write them. If they do not fit it returns "
                 "<code>nullptr</code> and leaves the field untouched.", ["mvp:fill", "lib:arena.allocate"],
                 ["arena", "points", "fixed", "a_alloc"]),
            step("app", "buf", "write 1000 points", "", ["mvp:fill"], ["points"]),
            step("app", "loan", "assign(source, \"roof lidar\")",
                 "Allocates 10 bytes and copies the text: a <code>Str</code> is UTF-8 bytes with a count, not "
                 "NUL-terminated.", ["mvp:fill", "lib:arena.seq"], ["arena", "source", "fixed", "a_assign"]),
            step("app", "loan", "publish(loan)",
                 "The sample's size is <code>arena().used()</code>: the fixed part plus what the arena placed. The "
                 "rest of the buffer is not part of the sample.", ["lib:typed.publish"], ["tpub", "free"]),
            step("tsub", "tsub", "take(): validate()",
                 "The generated <code>validate()</code> checks every sequence and string against the sample's size and "
                 "the field's bound, and validates the elements that have checks of their own (the enum in "
                 "<code>Detection</code>). A malformed sample is given back and counted.",
                 ["mvp:validate", "lib:typed.take"], ["tsub"]),
            step("tsub", "view", "view(points, 4096)",
                 "Reads the field once (<code>load_once</code>), since the publisher could still change it, then "
                 "checks offset, alignment and count against the sample. Returns a <code>Span&lt;Vec3&gt;</code>, or "
                 "<code>nullopt</code>.", ["mvp:read", "lib:arena.view"], ["tsub", "view", "a_view", "a_vp"]),
            step("tsub", "view", "text(source, 64)", "The same for the string: a <code>std::string_view</code> into "
                 "the sample, or <code>nullopt</code>.", ["mvp:read"], ["view", "a_vs"]),
            note(["tsub", "view"], "the views point into the pool",
                 "No copy: the span and the string view point into the publisher's buffer, valid while the sample is "
                 "held.", [], ["points", "source"]),
        ],
    },
    "api": ["zd::Seq", "zd::Str", "zd::Span", "zd::Arena", "zd::Arena::allocate", "zd::Arena::assign",
            "zd::SampleView", "zd::SampleView::view", "zd::SampleView::text", "zd::TypedPublisher::Loan::arena",
            "zd::TypedSubscriber::Sample::view"],
    "tests": ["typed_variable_parts_round_trip_through_the_arena", "typed_the_arena_refuses_what_does_not_fit",
              "typed_malformed_samples_are_rejected_before_anyone_reads_them",
              ("typed_a_view_never_leaves_the_sample_even_if_the_field_changes_later",
               "checks fields that point past the end, wrap around, are misaligned or exceed the reader's bound; that "
               "a field changed after validation is checked again rests on <code>view()</code> reading it on every "
               "call, which no test changes a field to show")],
    "pitfalls": [
        "Pass the field's bound as <code>max_count</code>, as the MVP does: a count above the bound is then refused "
        "too.",
        "Keep the <code>Sample</code> alive while you use a span or string view taken from it.",
    ],
}

# ------------------------------------------------------------------ 8. mixed_integrity

mixed_blocks = {
    "w": 940, "h": 360,
    "groups": [
        group("gp", "publisher: developed to B", 4, 4, 300, 352, "thread",
              "In the MVP one process; in practice usually separate processes."),
        group("gm", "shared", 330, 4, 280, 352, "memory", "The topic's objects."),
        group("gs", "subscriber: requires D", 636, 4, 300, 352, "thread",
              "A reader developed to a higher integrity than its publisher."),
    ],
    "blocks": [
        block("pub", "Publisher<Topic>", 20, 40, 268, 80, "lib",
              "<code>kIntegrity</code> comes from the topic (<code>integrity = B</code> in the IDL).",
              ["lib:publisher.ctor", "mvp:integrity"], sub="kIntegrity = kB"),
        block("papp", "application", 20, 160, 268, 70, "app", "Writes samples as usual.", sub="publishes"),
        block("pblock", "PublisherBlock", 346, 40, 248, 80, "pubmem", "The header carries the integrity.",
              ["api:zd::Layout::Header"], sub="header.integrity = B"),
        block("pool", "Pool", 346, 160, 248, 80, "pubmem",
              "The sample. The publisher could still change it while a reader checks it: in place, a check would "
              "prove nothing.", ["api:zd::Layout::Pool"], sub="may change at any time"),
        block("sub", "Subscriber<Topic>", 652, 40, 268, 80, "lib",
              "Requires D for zero copy; <code>zero_copy_allowed()</code> is false.", ["mvp:options"],
              sub="zero_copy_integrity = kD"),
        block("snap", "Snapshot", 652, 160, 268, 70, "private",
              "The subscriber's own memory: once copied, the sample can no longer change.",
              ["lib:typed.snapshot"], sub="copied, then checked"),
        block("sapp", "application", 652, 268, 268, 70, "app", "Reads the checked copy.", ["mvp:read"],
              sub="uses copy.value()"),
    ],
    "arrows": [
        arrow("a_int", "pub", "pblock", "write", "integrity B", "Written when the publisher starts.",
              ["lib:publisher.ctor"]),
        arrow("a_gate", "pblock", "sub", "read", "B < D", "No zero copy from this publisher.",
              ["lib:subscription.meet"]),
        arrow("a_sample", "papp", "pool", "write", "sample", "A WheelSpeed.", ["mvp:read"]),
        arrow("a_copy", "pool", "snap", "read", "memcpy", "<code>take_copy()</code> copies, then gives the buffer "
              "back at once.", ["lib:subscriber.take_copy"]),
        arrow("a_use", "snap", "sapp", "read", "checked copy", "The application reads the copy.", ["mvp:read"]),
    ],
}

MIXED_INTEGRITY = {
    "id": "mixed_integrity", "group": GROUP, "title": "A reader of higher integrity",
    "lead": "A subscriber that requires more integrity than its publisher has is refused zero copy and reads "
            "checked private copies instead.",
    "when": "<p>A safety-relevant consumer (say ASIL D) uses data from a producer developed to a lower level (say "
            "ASIL B) and must not depend on the producer behaving between the consumer's check and its use.</p>",
    "guarantees": [
        "A subscriber never reads in place from a publisher of lower integrity than it requires: <code>take()</code> "
        "is refused as misuse (<code>Misuse::kZeroCopyForbidden</code>).",
        "A snapshot is checked after it was copied into memory the publisher cannot reach: there is no gap between "
        "the check and the use.",
        "A snapshot is reused across takes: no allocation.",
    ],
    "body": """
<p>When a high-integrity reader consumes data from a lower-integrity producer, reading in place is unsafe even through
a read-only mapping: the producer may change the bytes between the reader's check and its use. The subscriber
declares the integrity it requires for zero copy, {{API:zd::Subscriber::Options|Options::zero_copy_integrity}}; the
publisher declares its own in the topic ({{API:zd::Traits::kIntegrity|kIntegrity}}, or <code>integrity</code> in
the IDL).</p>
<p>If the publisher's level is lower, the subscriber reads through
{{API:zd::TypedSubscriber::take_snapshot|take_snapshot()}}: a copy into its own memory, then the check. That costs
one copy of the sample; slots, grant and isolation are unchanged.</p>""",
    "mvp": "examples/mvp/mixed_integrity.cpp",
    "snippets": {
        "integrity": {"path": "idl/demo.zidl", "start": lit("topic WheelSpeedTopic : WheelSpeed {"), "block": True,
                      "title": "idl/demo.zidl: the publisher's integrity"},
        "options": {"start": lit("zd::Subscriber<Topic>::Options options;"),
                    "end": lit("zd::Subscriber<Topic> raw_sub = domain.subscribe(0, options);"),
                    "title": "a subscriber that requires D"},
        "report": {"start": lit("const char *const level[]"), "end": lit('raw_sub.zero_copy_allowed() ? "yes" : "no");'),
                   "title": "what the subscriber learned"},
        "read": {"start": lit("float speed = 0.f;"), "end": lit("speed = copy.value().speed_mps[0];"), "plus": 1,
                 "title": "in place if allowed, else a checked snapshot"},
    },
    "blocks": mixed_blocks,
    "seq": {
        "parts": [part("papp", "publisher app (B)"), part("pub", "Publisher"), part("mem", "shared"),
                  part("sub", "Subscriber (D)"), part("sapp", "subscriber app (D)")],
        "steps": [
            step("pub", "mem", "header.integrity = B",
                 "<code>WheelSpeedTopic</code> declares <code>integrity = B</code>; the publisher writes it into its "
                 "header when it starts.", ["mvp:integrity", "lib:publisher.ctor"], ["pub", "pblock", "a_int"]),
            step("sapp", "sub", "zero_copy_integrity = D",
                 "This subscriber may read in place only from publishers developed to D.", ["mvp:options"],
                 ["sapp", "sub"]),
            step("sub", "mem", "meet: B < D",
                 "When it meets the publisher, the subscriber reads the integrity once and compares: "
                 "<code>zero_copy_allowed()</code> is now false.", ["lib:subscription.meet", "mvp:report"],
                 ["sub", "pblock", "a_gate"]),
            step("papp", "mem", "publish a WheelSpeed", "", ["mvp:read"], ["papp", "pool", "a_sample"]),
            note(["sub", "sapp"], "zero copy not allowed: snapshots",
                 "The program checks <code>zero_copy_allowed()</code> and reads through a snapshot. A zero-copy "
                 "<code>take()</code> here would be refused as misuse (<code>Misuse::kZeroCopyForbidden</code>): with "
                 "<code>OnMisuse::kCount</code> it returns nothing and counts it; with <code>kTrap</code>, the "
                 "default in debug builds, it aborts. Reading in place would let a lower-integrity publisher change "
                 "the data between the check and the use.",
                 ["mvp:read", "lib:subscriber.take", "lib:misuse.enums"], ["sub"]),
            step("sapp", "sub", "take_snapshot(copy)", "The only way in for this subscriber.",
                 ["mvp:read", "lib:typed.take_snapshot"], ["sapp", "sub"]),
            step("mem", "sub", "memcpy; give back",
                 "<code>take_copy()</code> copies the sample into the subscriber's private memory and returns the "
                 "buffer at once.", ["lib:subscriber.take_copy"], ["pool", "snap", "a_copy"]),
            step("sub", "sub", "validate(copy)",
                 "The copy is checked; the publisher can no longer change it, so the check still holds when the "
                 "application reads it.", ["lib:typed.take_snapshot"], ["snap"]),
            step("sub", "sapp", "copy.value()", "", ["mvp:read"], ["snap", "sapp", "a_use"]),
        ],
    },
    "api": ["zd::Integrity", "zd::Subscriber::Options", "zd::Subscriber::publisher_integrity",
            "zd::Subscriber::zero_copy_allowed", "zd::Subscriber::take_copy", "zd::TypedSubscriber::take_snapshot",
            "zd::TypedSubscriber::Snapshot", "zd::Misuse"],
    "tests": ["typed_a_strict_subscriber_reads_a_lower_integrity_publisher_only_through_snapshots"],
    "pitfalls": [
        "The integrity a publisher declares is a claim of its developers; it decides only whether zero copy is "
        "allowed. It is not a security boundary.",
        "A <code>Snapshot</code> holds a whole buffer (<code>kBufferSize</code> bytes): create it once and reuse it.",
    ],
}

USECASES = [TYPED, VARIABLE_SIZE, MIXED_INTEGRITY]
