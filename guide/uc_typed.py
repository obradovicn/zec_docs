"""Use cases 6 to 8: typed samples from the IDL (plain C structs, lists and texts, readers of higher integrity).

Their programs and spec tree live in zec_direct: examples/mvp/{typed,variable_size,mixed_integrity}.cpp and
examples/mvp/idl/, from which CMake generates each use case's deployment with zidl.
"""
from diagrams import arrow, block, group, lit, note, part, step

GROUP = "Typed samples"
SPEC = "examples/mvp/idl/"

# ------------------------------------------------------------------ 6. typed

typed_blocks = {
    "w": 940, "h": 410,
    "groups": [
        group("build", "build time", 4, 4, 932, 120, "build",
              "CMake runs zidl when a spec file changes: <code>zc_idl_generate()</code>, one target per deployment.",
              ["doc:cmake.idl_mvps"]),
        group("pw", "process: speed_writer (ASIL B)", 4, 140, 300, 266, "process", "A process of its own."),
        group("shm", "shared", 330, 140, 280, 266, "memory", "The topic's objects."),
        group("pr", "process: speed_reader (ASIL B)", 636, 140, 300, 266, "process", "A process of its own."),
    ],
    "blocks": [
        block("spec", "examples/mvp/idl", 20, 36, 220, 70, "build",
              "The model <code>WheelSpeed</code> (<code>idl/demo.lua</code>), what each app publishes or subscribes "
              "to (<code>apps/*/io.lua</code>), and deployment <code>typed</code> (<code>deploy/typed.lua</code>): one "
              "channel on zec_direct, both processes developed to ASIL B.",
              ["mvp:model", "mvp:writer_io", "mvp:reader_io", "mvp:deploy"], sub="model · io.lua · deployment"),
        block("zidl", "zidl", 330, 36, 220, 70, "build",
              "Checks the files together, and derives the channel's Config, its slot table and each subscriber's "
              "setup.", ["doc:zidl.cli", "doc:zidl.cmake"], sub="check · generate"),
        block("gen", "generated headers", 640, 36, 280, 70, "build",
              "<code>models.hpp</code>: <code>WheelSpeed</code> in plain C, with <code>static_assert</code>s on its "
              "size, alignment and every offset. <code>channels.hpp</code>: the channel's struct, which is the "
              "Config, with the layout id and the slot table. <code>speed_writer/io.hpp</code> and "
              "<code>speed_reader/io.hpp</code>: a class <code>Io</code> per app.", ["doc:cmake.idl_mvps"],
              sub="models · channels · io.hpp"),
        block("wio", "speed_writer::Io", 20, 176, 268, 70, "lib",
              "Its member <code>speeds</code> is a <code>zc::idl::Writer</code>: a TopicServer, which admits the "
              "deployment's uids, and its Publisher.", ["api:zi::Writer", "lib:idl.writer.allow"],
              sub="speeds: Writer"),
        block("wapp", "application", 20, 300, 268, 80, "app",
              "Writes the fields of the loaned <code>WheelSpeed</code>, then publishes it.", ["mvp:write"],
              sub="loan · write · publish"),
        block("pool", "Pool", 346, 300, 248, 80, "pubmem",
              "A <code>WheelSpeed</code> at the start of each buffer: 32 bytes of a 64-byte buffer.",
              ["api:zd::Layout::Pool"], sub="a WheelSpeed per buffer"),
        block("pblock", "PublisherBlock", 346, 176, 248, 70, "pubmem",
              "The header carries the layout id as the type id, which the reader checks before it joins.",
              ["lib:layout.objects"], sub="header: type id"),
        block("rio", "speed_reader::Io", 652, 176, 268, 70, "lib",
              "Its member <code>speed_in</code> is a <code>zc::idl::Reader</code>: a TopicClient, which asks for "
              "slot 0, and its Subscriber. It checks every sample before the application sees it.",
              ["api:zi::Reader", "lib:idl.reader.take"], sub="speed_in: Reader"),
        block("rapp", "application", 652, 300, 268, 80, "app", "Reads the writer's <code>WheelSpeed</code> in place.",
              ["mvp:read"], sub="const WheelSpeed&"),
    ],
    "arrows": [
        arrow("f_in", "spec", "zidl", "flow", "reads", "zidl reads every <code>.lua</code> file under the root.",
              ["doc:zidl.cli"]),
        arrow("f_gen", "zidl", "gen", "flow", "generates", "Into the build tree, only the files that change.",
              ["doc:zidl.cmake"]),
        arrow("f_w", "gen", "wio", "flow", "", "<code>speed_writer/io.hpp</code>.", ["mvp:write"],
              fs="b", fp=0.1, ts="t"),
        arrow("f_r", "gen", "rio", "flow", "", "<code>speed_reader/io.hpp</code>.", ["mvp:read"],
              fs="b", fp=0.9, ts="t"),
        arrow("a_loan", "wapp", "wio", "call", "loan · publish", "The application calls its Writer.", ["mvp:write"]),
        arrow("a_write", "wapp", "pool", "write", "fields in place", "Through <code>operator-&gt;</code>.",
              ["mvp:write"]),
        arrow("a_id", "wio", "pblock", "write", "type id", "The layout id, written when the publisher starts.",
              ["lib:publisher.ctor"]),
        arrow("a_check", "pblock", "rio", "read", "type id checked", "Another layout or type is refused.",
              ["lib:subscription.meet"]),
        arrow("a_read", "pool", "rapp", "read", "const WheelSpeed&", "The writer's struct, in place.", ["mvp:read"]),
        arrow("a_take", "rapp", "rio", "call", "wait_for()", "The application asks its Reader.", ["mvp:read"]),
    ],
}

TYPED = {
    "id": "typed", "group": GROUP, "title": "Typed samples from an IDL",
    "lead": "A model, the apps that write and read it, and a deployment are described in Lua; zidl generates each "
            "app's <code>Io</code>, and the reader reads the writer's struct in place.",
    "when": "<p>Several programs exchange structured data and must agree on its layout, its name, its configuration "
            "and on who may read it: checked by tools and by the compiler rather than by convention.</p>",
    "guarantees": [
        "The sample is the model's plain C struct, read in place: no serialization, no copy.",
        "Its layout is pinned: <code>models.hpp</code> does not compile if a compiler lays the struct out "
        "differently.",
        "Writer and reader compile one Config and one layout id from one deployment; a reader of another layout or "
        "type is refused before it reads anything.",
        "Every sample passes the reader's checks before the application sees it: counts within their maximum and "
        "bools 0 or 1 always, and here the model's ranges and enum codes (<code>validation.range</code>).",
        "Only the uids the deployment names may join the channel.",
    ],
    "body": """
<p>The model (<code>idl/demo.lua</code>) says what a <code>WheelSpeed</code> is. Each app's <code>io.lua</code> says what
it publishes or subscribes to. The deployment (<code>deploy/typed.lua</code>) puts the channel on zec_direct and gives
each process its integrity and uid. zidl checks them together, and generates per process <code>&lt;app&gt;/io.hpp</code>:
a class <code>Io</code> whose members are a {{API:zi::Writer}} or a {{API:zi::Reader}}. The channel's struct in
<code>channels.hpp</code> is the Config of both sides (see the section on the IDL).</p>
<p>The layer is thin. A Writer is a TopicServer with its {{API:zd::Publisher}}; a loan is the model's struct in the
loaned buffer, not cleared. A Reader is a TopicClient with its {{API:zd::Subscriber}}; it checks every sample before it
hands it out. Everything said about the Publisher and the Subscriber holds here.</p>""",
    "mvp": "examples/mvp/typed.cpp",
    "snippets": {
        "model": {"path": SPEC + "idl/demo.lua", "start": lit("-- Fixed size: 32 bytes in plain C, read in place."),
                  "end": lit("counter = integer { range = {0, 0xFFFFFFFF} },"), "plus": 1,
                  "title": "idl/demo.lua: WheelSpeed"},
        "writer_io": {"path": SPEC + "apps/speed_writer/io.lua", "start": None, "whole": True, "title": "apps/speed_writer/io.lua"},
        "reader_io": {"path": SPEC + "apps/speed_reader/io.lua", "start": None, "whole": True, "title": "apps/speed_reader/io.lua"},
        "deploy": {"path": SPEC + "deploy/typed.lua", "start": None, "whole": True, "title": "deploy/typed.lua"},
        "write": {"start": lit("speed_writer::Io io(options);"),
                  "end": lit("return io.speeds.publish(std::move(loan)) ? 0 : 1;"), "title": "the writer"},
        "read": {"start": lit("speed_reader::Io io(options);"), "end": lit("return speed->counter == 1 ? 0 : 1;"),
                 "title": "the reader"},
        "fork": {"start": lit("zc::idl::Options options;"), "end": lit("std::exit(read_speed(options));"),
                 "title": "two processes, one user"},
    },
    "blocks": typed_blocks,
    "seq": {
        "parts": [part("zidl", "zidl (build)"), part("w", "speed_writer"), part("mem", "pool · block"),
                  part("r", "speed_reader")],
        "steps": [
            step("zidl", "zidl", "generate typed",
                 "zidl checks the spec tree and generates the deployment: <code>models.hpp</code> with "
                 "<code>WheelSpeed</code> and <code>static_assert</code>s on its size, alignment and every offset; "
                 "<code>channels.hpp</code> with the channel's struct, which is the Config, the layout id and the slot "
                 "table; an <code>io.hpp</code> per process.", ["mvp:model", "mvp:deploy", "doc:zidl.cmake"],
                 ["spec", "zidl", "gen", "f_in", "f_gen"]),
            step("w", "mem", "Io(): topic, type id",
                 "The Writer creates the topic's objects and its socket; its Publisher writes the layout id into the "
                 "header as the type id.", ["mvp:write", "api:zi::Writer", "lib:publisher.ctor"],
                 ["wio", "pblock", "a_id", "f_w"]),
            step("r", "w", "Io(): hello, slot 0",
                 "The Reader connects and asks for its slot. The Writer's allow callback admits the uids of the slot "
                 "table; in the program both processes run as one user (<code>Options::same_user</code>).",
                 ["mvp:fork", "lib:idl.reader.connect", "lib:idl.writer.allow"], ["rio", "wio", "f_r"]),
            step("r", "mem", "meet: same type id?",
                 "The subscriber reads the header before it joins: another layout or type is refused with "
                 "<code>Refusal::kTypeMismatch</code>.", ["lib:subscription.meet"], ["rio", "pblock", "a_check"]),
            step("w", "mem", "loan(): a WheelSpeed",
                 "The loan is the model's struct in the loaned buffer, constructed without clearing it: the writer "
                 "writes every field.", ["mvp:write", "lib:idl.loan.ctor", "lib:idl.write_handle"],
                 ["wapp", "wio", "pool", "a_loan", "a_write"]),
            step("w", "mem", "publish(loan): 32 bytes", "The size is always <code>sizeof(WheelSpeed)</code>.",
                 ["lib:idl.writer.publish"], ["wio", "a_loan"]),
            step("r", "r", "wait_for(2s): check()",
                 "The Reader takes the sample and runs the generated check: here <code>health</code> must be one of "
                 "its codes. A sample that fails is given back at once and counted in <code>rejected()</code>; the "
                 "application never sees it.", ["mvp:read", "lib:idl.reader.take", "lib:idl.reader.judge"],
                 ["rio", "a_take"]),
            step("mem", "r", "const WheelSpeed& in place", "The writer's struct, in the pool.", ["mvp:read"],
                 ["pool", "rapp", "a_read"]),
        ],
    },
    "api": ["zi::Writer", "zi::Writer::Loan", "zi::Reader", "zi::Reader::Taken", "zi::Options", "zi::Verdict",
            "zi::Rejected", "zd::Refusal"],
    "tests": ["idl_plain_c_reads_in_place_and_as_snapshot", "direct_a_subscriber_refuses_a_publisher_of_another_type",
              "idl_checks_reject_what_breaks_the_model", "idl_slot_table_refuses_other_uids"],
    "pitfalls": [
        "<code>loan()</code> does not clear the buffer: write every field, or the reader gets what an earlier sample "
        "left there.",
        "<code>Options::same_user</code> admits every process of this user, to any slot: for tests and development. "
        "In a vehicle the deployment's uids decide.",
        "A <code>Taken</code> must not outlive its Reader.",
    ],
}

# ------------------------------------------------------------------ 7. variable_size

var_blocks = {
    "w": 940, "h": 370,
    "groups": [
        group("buf", "one loaned buffer: kBufferSize = 49 600 bytes, a PointCloud of 49 568", 4, 112, 932, 124,
              "memory", "zidl sized it for the maximum: 4096 points, 16 detections, 64 characters. The fields are "
              "in name order.", ["mvp:model"], lb=True),
    ],
    "blocks": [
        block("loan", "Writer::Loan", 20, 14, 230, 70, "lib",
              "The model's struct in the loaned buffer, not cleared.", ["lib:idl.loan.ctor"], sub="a PointCloud"),
        block("list", "List<T, N> · Text<N>", 640, 14, 280, 70, "lib",
              "A count and room for the maximum. <code>resize()</code> and <code>assign()</code> refuse what does not "
              "fit; <code>view()</code> reads the count once and bounds it.", ["api:zi::List", "lib:idl.list"],
              sub="resize() · assign() · view()"),
        block("det", "detections: 0 of 16", 20, 142, 180, 76, "pubmem",
              "A <code>List&lt;Detection, 16&gt;</code>: the count, then room for 16.", ["mvp:fill"],
              sub="324 B at 0"),
        block("origin", "origin", 210, 142, 80, 76, "pubmem", "A <code>Vec3</code>.", ["mvp:fill"], sub="12 B"),
        block("points", "points: 1000 of 4096", 300, 142, 330, 76, "pubmem",
              "A <code>List&lt;Vec3, 4096&gt;</code>: the count, then room for 4096 points of 12 bytes. Not a "
              "pointer and not an offset: it means the same in every mapping.", ["mvp:fill"],
              sub="49 156 B at 336"),
        block("source", "source", 640, 142, 140, 76, "pubmem",
              "A <code>Text&lt;64&gt;</code>: the length, then the characters, without a terminator.", ["mvp:fill"],
              sub="68 B at 49 492"),
        block("stamp", "stamp", 790, 142, 130, 76, "pubmem", "A time in ns.", ["mvp:fill"], sub="8 B at 49 560"),
        block("rsub", "Reader::Taken", 20, 284, 230, 66, "lib",
              "Checked before the application sees it: every count within its maximum.", ["lib:idl.reader.take"],
              sub="a checked sample"),
        block("view", "view()", 300, 284, 300, 66, "lib",
              "Reads the count once and bounds it by the maximum: a <code>Span</code> of the items, a "
              "<code>std::string_view</code> of the text.", ["api:zi::List::view", "api:zi::Text::view"],
              sub="Span<Vec3> · string_view"),
    ],
    "arrows": [
        arrow("a_resize", "loan", "points", "write", "resize(1000) · items[i]",
              "Sets the count, then writes the items in place.", ["mvp:fill"], fs="b", fp=0.7, ts="t", tp=0.2),
        arrow("a_assign", "loan", "source", "write", "assign(…)", "Copies the characters and sets the length.",
              ["mvp:fill"], fs="r", fp=0.5, ts="t", tp=0.4),
        arrow("a_view", "rsub", "view", "call", "view()", "The application asks for the items.", ["mvp:read"]),
        arrow("a_vp", "points", "view", "read", "Span<Vec3>", "At most 4096 items, whatever the count says.",
              ["lib:idl.list"], fs="b", fp=0.5, ts="t", tp=0.6),
        arrow("a_vs", "source", "view", "read", "string_view", "At most 64 characters.", ["lib:idl.text"],
              fs="b", fp=0.3, ts="t", tp=0.92),
    ],
}

VARIABLE_SIZE = {
    "id": "variable_size", "group": GROUP, "title": "Variable-size samples",
    "lead": "A list keeps its count and room for its maximum, a text its length and its characters: one struct of "
            "fixed size, without pointers; a reader reads each count once and never past the maximum.",
    "when": "<p>Samples vary in size, such as point clouds, object lists and names, but must still be read in place "
            "and must not let a faulty writer make a reader step outside the buffer.</p>",
    "guarantees": [
        "A sample is one struct of fixed size: lists, texts and maps hold a count and room for their maximum. There "
        "are no pointers and no offsets, so a sample means the same in every process's mapping.",
        "A reader never steps outside a list or a text: <code>view()</code> reads the count once and never returns "
        "more than the maximum, so a count that a faulty writer changes later cannot lead outside.",
        "A sample with a count above its maximum is given back before the application sees it "
        "(<code>Verdict::kMalformed</code>).",
        "<code>resize()</code>, <code>assign()</code> and <code>insert()</code> refuse what does not fit, and then "
        "change nothing.",
    ],
    "body": """
<p>In plain C, the representation every model has, <code>list(T) { max = N }</code> is a {{API:zi::List|List&lt;T, N&gt;}}:
a count and room for <code>N</code> items. A text is a {{API:zi::Text|Text&lt;N&gt;}}, a map a {{API:zi::Map|Map}}, an
optional an {{API:zi::Optional|Optional}}. The sample stays one struct of fixed size, and zidl sizes the buffer for
the maximum.</p>
<p>The writer sets the counts. The reader reaches the items through <code>view()</code>, which reads the count once and
bounds it by the maximum. The generated check rejects a sample whose count is above its maximum before the
application sees it. The price is room: the buffer holds the maximum, used or not. A large list can have a
representation of its own instead, laid out in columns for the code that reads it (see the section on the IDL).</p>""",
    "mvp": "examples/mvp/variable_size.cpp",
    "snippets": {
        "model": {"path": SPEC + "idl/demo.lua", "start": lit("-- Up to 4096 points, 16 detections"),
                  "end": lit('source     = text { charset = "ascii", max = 64 },'), "plus": 1,
                  "title": "idl/demo.lua: PointCloud"},
        "fill": {"start": lit("auto loan    = io.clouds.loan();"),
                 "end": lit("return io.clouds.publish(std::move(loan)) ? 0 : 1;"), "title": "setting the counts"},
        "read": {"start": lit("auto             cloud = io.cloud_in.wait_for(2s);"),
                 "end": lit('return points.size() == 1000 && source == "roof lidar" ? 0 : 1;'),
                 "title": "reading through view()"},
    },
    "blocks": var_blocks,
    "seq": {
        "parts": [part("app", "writer app"), part("loan", "Loan"), part("buf", "buffer"), part("r", "Reader"),
                  part("view", "view()")],
        "steps": [
            step("app", "loan", "io.clouds.loan()",
                 "The <code>PointCloud</code> in the loaned buffer, not cleared: every count still holds what an "
                 "earlier sample left there.", ["mvp:fill", "lib:idl.loan.ctor"], ["loan"]),
            step("app", "buf", "points.resize(1000)",
                 "Sets the count; above 4096 it returns <code>false</code> and changes nothing.",
                 ["mvp:fill", "lib:idl.list"], ["loan", "list", "points", "a_resize"]),
            step("app", "buf", "points.items[i] = …", "The items are written in place.", ["mvp:fill"], ["points"]),
            step("app", "buf", "detections.resize(0)", "Every count is set, since <code>loan()</code> does not clear.",
                 ["mvp:fill"], ["det"]),
            step("app", "buf", "source.assign(\"roof lidar\")",
                 "Copies 10 characters and sets the length; above 64 it returns <code>false</code>.",
                 ["mvp:fill", "lib:idl.text"], ["source", "a_assign"]),
            step("app", "loan", "publish(loan)",
                 "Always <code>sizeof(PointCloud)</code>, 49 568 bytes: the sample has a fixed size.",
                 ["lib:idl.writer.publish"], ["loan"]),
            step("r", "r", "wait_for(): check()",
                 "The generated check reads each count once. Above its maximum, the sample is given back and counted "
                 "as malformed.", ["mvp:read", "lib:idl.reader.take"], ["rsub"]),
            step("r", "view", "points.view()",
                 "Reads the count once and bounds it by 4096: a <code>Span&lt;Vec3&gt;</code> of the items.",
                 ["mvp:read", "lib:idl.list"], ["rsub", "view", "a_view", "a_vp"]),
            step("r", "view", "source.view()",
                 "The same for the text: a <code>std::string_view</code> of at most 64 characters.",
                 ["mvp:read", "lib:idl.text"], ["view", "a_vs"]),
            note(["r", "view"], "the views point into the pool",
                 "No copy: the span and the string view point into the writer's buffer. They are valid while the "
                 "sample is held.", [], ["points", "source"]),
        ],
    },
    "api": ["zi::List", "zi::List::view", "zi::List::resize", "zi::Text", "zi::Text::assign", "zi::Map",
            "zi::Optional", "zi::Span"],
    "tests": ["idl_plain_c_reads_in_place_and_as_snapshot", "idl_checks_reject_what_breaks_the_model",
              ("idl_crc32c_and_views_keep_their_bounds",
               "shows, for a column, that a count above the capacity reads as the capacity; <code>List::view()</code> "
               "bounds a count the same way, which no test shows for a list")],
    "pitfalls": [
        "Set every count: <code>loan()</code> does not clear the buffer, so a list you do not resize keeps the count "
        "of an earlier sample.",
        "The buffer holds the maximum, used or not. For a large list that few readers read, a representation of "
        "columns lets each reader copy or touch only what it reads.",
        "Keep the <code>Taken</code> alive while you use a span or a string view taken from it.",
    ],
}

# ------------------------------------------------------------------ 8. mixed_integrity

mixed_blocks = {
    "w": 940, "h": 360,
    "groups": [
        group("gp", "speed_writer: developed to B", 4, 4, 300, 352, "process", "A process of its own."),
        group("gm", "shared", 330, 4, 280, 352, "memory", "The topic's objects."),
        group("gs", "speed_reader: developed to D", 636, 4, 300, 352, "process",
              "The same app as in the use case typed, in another deployment."),
    ],
    "blocks": [
        block("pub", "Writer", 20, 40, 268, 80, "lib",
              "The channel's <code>kIntegrity</code> is the writer's level from the deployment.",
              ["mvp:deploy", "lib:publisher.ctor"], sub="kIntegrity = kB"),
        block("papp", "application", 20, 160, 268, 70, "app", "Writes samples as in the use case typed.",
              sub="publishes"),
        block("pblock", "PublisherBlock", 346, 40, 248, 80, "pubmem", "The header carries the integrity.",
              ["api:zd::Layout::Header"], sub="header.integrity = B"),
        block("pool", "Pool", 346, 160, 248, 80, "pubmem",
              "The sample. The writer could still change it while a reader checks it: in place, a check would "
              "prove nothing.", ["api:zd::Layout::Pool"], sub="may change at any time"),
        block("sub", "Reader", 652, 40, 268, 80, "lib",
              "Its setup, generated from the deployment, says <code>kTake = kSnapshot</code> and "
              "<code>kZeroCopyIntegrity = kD</code>.", ["mvp:setup", "api:zi::Take"], sub="snapshots"),
        block("snap", "private copy", 652, 160, 268, 70, "private",
              "The Reader's own memory: once copied, the sample can no longer change.", ["lib:idl.reader.take"],
              sub="copied, then checked"),
        block("sapp", "application", 652, 268, 268, 70, "app", "Reads the checked copy: the same code as in place.",
              ["mvp:read"], sub="wait_for(2s)"),
    ],
    "arrows": [
        arrow("a_int", "pub", "pblock", "write", "integrity B", "Written when the publisher starts.",
              ["lib:publisher.ctor"]),
        arrow("a_gate", "pblock", "sub", "read", "B < D", "No zero copy from this writer.",
              ["lib:subscription.meet"]),
        arrow("a_sample", "papp", "pool", "write", "sample", "A <code>WheelSpeed</code>.", ["mvp:read"]),
        arrow("a_copy", "pool", "snap", "read", "memcpy", "<code>take_copy()</code> copies, then gives the buffer "
              "back at once.", ["lib:subscriber.take_copy"]),
        arrow("a_use", "snap", "sapp", "read", "checked copy", "The application reads the copy.", ["mvp:read"]),
    ],
}

MIXED_INTEGRITY = {
    "id": "mixed_integrity", "group": GROUP, "title": "A reader of higher integrity",
    "lead": "The deployment says that the reader is developed to a higher integrity than its writer; zidl gives it "
            "snapshots, checked private copies. Its code does not change.",
    "when": "<p>A safety-relevant consumer (say ASIL D) uses data from a producer developed to a lower level (say "
            "ASIL B) and must not depend on the producer behaving between the consumer's check and its use.</p>",
    "guarantees": [
        "A reader never reads in place from a writer of lower integrity: zidl sets its "
        "<code>zero_copy_integrity</code> to its own level, and the library refuses a zero-copy <code>take()</code> "
        "as misuse (<code>Misuse::kZeroCopyForbidden</code>).",
        "A snapshot is checked after it was copied into memory the writer cannot reach: there is no gap between the "
        "check and the use.",
        "The reader's code is the code that reads in place: the deployment decides, and the generated setup carries "
        "the decision.",
        "With a representation of columns and <code>read</code>, a snapshot copies only the header and the columns "
        "the reader reads.",
    ],
    "body": """
<p>The two apps are those of the use case typed; only the deployment differs (<code>deploy/mixed_integrity.lua</code>):
<code>speed_reader</code> is developed to ASIL D, <code>speed_writer</code> to B. zidl derives the reader's setup:
{{API:zi::Take|Take::kSnapshot}}, and <code>zero_copy_integrity</code> D for its {{API:zd::Subscriber::Options|Subscriber}}.
The library then refuses zero copy from the B writer, and the Reader copies each sample into its own memory with
{{API:zd::Subscriber::take_copy|take_copy()}} before it checks it.</p>
<p>A copy costs one <code>memcpy</code> of the sample per take; slots, grant and isolation are unchanged. When the
channel has a representation of columns and the reader states <code>read</code>, the copy is partial: the header and
the columns it reads (<code>Take::kPartialSnapshot</code>; see the section on the IDL). A reader may read a writer of
lower integrity in place only on a transport that seals the published buffers, and only when it states
<code>snapshot = false</code>.</p>""",
    "mvp": "examples/mvp/mixed_integrity.cpp",
    "snippets": {
        "deploy": {"path": SPEC + "deploy/mixed_integrity.lua", "start": None, "whole": True, "title": "deploy/mixed_integrity.lua"},
        "setup": {"start": lit("static_assert(speed_reader::SpeedInSetup::kTake == zc::idl::Take::kSnapshot,"),
                  "end": lit('"D reads B as snapshots");'), "title": "what zidl derived"},
        "read": {"start": lit("auto speed = io.speed_in.wait_for(2s);"),
                 "end": lit("return speed && speed->speed.fl == 27.8f"), "title": "the same call as in place"},
    },
    "blocks": mixed_blocks,
    "seq": {
        "parts": [part("papp", "writer app (B)"), part("pub", "Writer"), part("mem", "shared"),
                  part("sub", "Reader (D)"), part("sapp", "reader app (D)")],
        "steps": [
            step("pub", "mem", "header.integrity = B",
                 "The channel's struct carries <code>kIntegrity = kB</code>, the writer's level in the deployment; "
                 "the publisher writes it into its header when it starts.", ["mvp:deploy", "lib:publisher.ctor"],
                 ["pub", "pblock", "a_int"]),
            step("sapp", "sub", "setup: kSnapshot, D",
                 "zidl compared the levels: D is above B, and the reader states no <code>snapshot</code>, so it takes "
                 "snapshots, and may read in place only from writers developed to D.", ["mvp:setup", "api:zi::Take"],
                 ["sapp", "sub"]),
            step("sub", "mem", "meet: B < D",
                 "When it meets the publisher, the subscriber reads the integrity once and compares: "
                 "<code>zero_copy_allowed()</code> is false.", ["lib:subscription.meet", "mvp:read"],
                 ["sub", "pblock", "a_gate"]),
            step("papp", "mem", "publish a WheelSpeed", "", ["mvp:read"], ["papp", "pool", "a_sample"]),
            step("sapp", "sub", "wait_for(2s)", "The same call as in place.", ["mvp:read", "lib:idl.reader.take"],
                 ["sapp", "sub"]),
            step("mem", "sub", "take_copy(); give back",
                 "The Reader copies the sample into its private memory and returns the buffer at once.",
                 ["lib:subscriber.take_copy"], ["pool", "snap", "a_copy"]),
            step("sub", "sub", "check(copy)",
                 "The copy is checked; the writer can no longer change it, so the check still holds when the "
                 "application reads it.", ["lib:idl.reader.judge"], ["snap"]),
            note(["sub", "sapp"], "zero copy refused",
                 "A zero-copy <code>take()</code> from this subscriber would be refused as misuse "
                 "(<code>Misuse::kZeroCopyForbidden</code>): with <code>OnMisuse::kCount</code> it returns nothing "
                 "and counts it; with <code>kTrap</code>, the default in debug builds, it aborts. The Reader never "
                 "calls it here.", ["lib:subscriber.take", "lib:misuse.enums"], ["sub"]),
            step("sub", "sapp", "the checked copy", "", ["mvp:read"], ["snap", "sapp", "a_use"]),
        ],
    },
    "api": ["zd::Integrity", "zi::Take", "zd::Subscriber::Options", "zd::Subscriber::publisher_integrity",
            "zd::Subscriber::zero_copy_allowed", "zd::Subscriber::take_copy", "zi::Reader::take", "zd::Misuse"],
    "tests": ["idl_plain_c_reads_in_place_and_as_snapshot", "idl_columns_read_in_place_and_as_partial_snapshot",
              "idl_hold_limits_what_a_subscriber_keeps"],
    "pitfalls": [
        "The integrity a process is developed to is a claim of its developers, written in the deployment; it decides "
        "only whether zero copy is allowed. It is not a security boundary.",
        "Each snapshot buffer holds a whole buffer (<code>kBufferSize</code> bytes): the Reader allocates "
        "<code>hold</code> of them once.",
    ],
}

USECASES = [TYPED, VARIABLE_SIZE, MIXED_INTEGRITY]
