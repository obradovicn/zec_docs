"""Use cases 12 to 19: the IDL layer (typed samples, variable size, readers of higher integrity, partial
snapshots, checks, history, the slot table, one program for every deployment).

Their programs and spec tree live in zec_direct: examples/mvp/*.cpp and examples/mvp/idl/, from which CMake
generates each use case's deployment with zidl.
"""
from diagrams import arrow, block, group, lit, note, part, step

GROUP = "IDL"
SPEC = "examples/mvp/idl/"

# ------------------------------------------------------------------ 12. typed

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

# ------------------------------------------------------------------ 13. variable_size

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

# ------------------------------------------------------------------ 14. mixed_integrity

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

# ------------------------------------------------------------------ 15. partial_snapshot

partial_blocks = {
    "w": 940, "h": 400,
    "groups": [
        group("gw", "cloud_writer: developed to QM", 4, 4, 250, 392, "process", "A process of its own."),
        group("gm", "one buffer: PointCloud as columns, 49 664 bytes", 270, 4, 400, 392, "memory",
              "The layout of <code>idl/demo_columns.lua</code>: the header, then a column per field of a point. "
              "Each column starts on a cache line of its own.", ["mvp:repr"]),
        group("gr", "cloud_checker: developed to ASIL B", 686, 4, 250, 392, "process", "A process of its own."),
    ],
    "blocks": [
        block("wio", "cloud_writer::Io", 20, 40, 218, 80, "lib",
              "Its member <code>clouds</code> is a Writer. Its view, <code>Clouds</code>, has a method for each field "
              "and each column.", ["api:zi::Writer", "mvp:write"], sub="clouds: Writer"),
        block("wapp", "application", 20, 200, 218, 90, "app",
              "Writes the stamp, the origin, 1000 points and the source through the view, then publishes.",
              ["mvp:write"], sub="loan · write · publish"),
        block("hdr", "header", 286, 40, 368, 64, "pubmem",
              "192 bytes: the stamp; <code>origin.x</code>, <code>.y</code> and <code>.z</code>, the fields of a "
              "nested <code>Vec3</code>, by their path; the count of points. On a cache line of its own: the count of "
              "detections, and the source.", ["mvp:repr"], sub="192 B: stamp · origin · counts · source"),
        block("colx", "points[].x", 286, 118, 368, 46, "pubmem", "4096 floats. The checker does not read them.",
              ["mvp:repr"], sub="16 384 B: not copied"),
        block("coly", "points[].y", 286, 176, 368, 46, "pubmem", "4096 floats. The checker does not read them.",
              ["mvp:repr"], sub="16 384 B: not copied"),
        block("colz", "points[].z", 286, 234, 368, 46, "pubmem",
              "4096 floats, of which the writer uses 1000: the column that the checker reads.", ["mvp:repr"],
              sub="16 384 B: 1000 × 4 B copied"),
        block("det", "detections", 286, 292, 368, 46, "pubmem",
              "Five columns of at most 16 elements. The checker does not read them.", ["mvp:repr"],
              sub="240 B: not copied"),
        block("rio", "cloud_checker::Io", 702, 40, 218, 72, "lib",
              "Its member <code>heights</code> is a Reader. Its setup says <code>kPartialSnapshot</code>, "
              "<code>kHeaderBytes</code> 192, and one <code>Region</code>: <code>points[].z</code>.",
              ["mvp:setup", "api:zi::Reader", "api:zi::Region"], sub="heights: kPartialSnapshot"),
        block("copy", "private copy", 702, 130, 218, 160, "private",
              "The Reader's own buffer: the header, then the heights, at the same offsets as in the writer's buffer. "
              "4 192 bytes for 1000 points; at most 16 576 bytes, 33% of the sample. The Reader checks the copy "
              "before the application sees it.", ["lib:idl.reader.copy_read", "lib:idl.reader.judge"],
              sub="header + 1000 heights: 4 192 B"),
        block("rapp", "application", 702, 310, 218, 70, "app",
              "Reads the copy through the view <code>Heights</code>: <code>stamp()</code> and "
              "<code>points().z()</code>, nothing else.", ["mvp:read"], sub="the lowest point"),
    ],
    "arrows": [
        arrow("a_call", "wapp", "wio", "call", "loan · publish", "The application asks its Writer.", ["mvp:write"]),
        arrow("a_write", "wapp", "gm", "write", "in place",
              "The header fields, <code>points().resize(1000)</code>, and the columns <code>x()</code>, "
              "<code>y()</code> and <code>z()</code>, element by element.", ["mvp:write"]),
        arrow("a_hdr", "hdr", "copy", "read", "", "<code>copy_read()</code> copies the 192 bytes of the header "
              "first.", ["lib:idl.reader.copy_read"], fs="r", fp=0.75, ts="l", tp=0.1, t="the header"),
        arrow("a_z", "colz", "copy", "read", "count × 4 B",
              "Then as many heights as the copied header counts, at most 4096.", ["lib:idl.reader.copy_read"],
              fs="r", fp=0.5, ts="l", tp=0.8),
        arrow("a_use", "copy", "rapp", "read", "Heights", "The application reads the checked copy.", ["mvp:read"]),
    ],
}

PARTIAL_SNAPSHOT = {
    "id": "partial_snapshot", "group": GROUP, "title": "Copy only what you read",
    "lead": "A reader of higher integrity must read a copy. With the model laid out in columns and a stated "
            "<code>read</code>, zidl makes the copy hold only the header and the columns that the reader reads.",
    "when": "<p>A safety-relevant consumer reads a few fields of a large sample from a producer of lower integrity, "
            "for example the heights of a point cloud, and a copy of the whole sample costs too much.</p>",
    "guarantees": [
        "The copy holds the header and the columns that the reader states in <code>read</code>: here 4 192 bytes of a "
        "49 664-byte cloud of 1000 points, and at most 16 576 bytes (33%).",
        "The copy agrees with its own counts: the Reader copies each column as far as the copied header counts, at "
        "most to its capacity, whatever the writer does meanwhile.",
        "The Reader checks the copy before the application sees it. The application never sees the writer's "
        "buffer.",
        "The view of the copy has only the fields in <code>read</code>: code that reads a column that was not copied "
        "does not compile.",
        "The writer gets its buffer back before the checks: after two <code>memcpy</code>.",
    ],
    "body": """
<p>The deployment puts the channel on zec_direct in a representation of its own, <code>PointCloud.columns</code>
(<code>idl/demo_columns.lua</code>). The header holds the scalar fields, the fields of the nested <code>origin</code> by
their path, and the count of each list. Then each field of a point has a column. The checker's <code>io.lua</code> states
what it reads: <code>stamp</code> and <code>points[].z</code>. How to write such a file:
<a href="idl.html#repr-howto">How to write a representation</a>.</p>
{{CODE:mvp:repr}}
<p>The checker is developed to ASIL B and the writer to QM, so the checker reads a copy. It states <code>read</code> and
checks no CRC, so zidl makes the copy partial: {{API:zi::Take|Take::kPartialSnapshot}}, with the size of the header
and a {{API:zi::Region|Region}} for each column that it reads. The Reader takes the buffer in place, copies the header,
then as many heights as the copied header counts. Then it gives the buffer back and checks the copy. Because the Reader
takes the buffer in place to copy it, zidl sets the subscriber's <code>zero_copy_integrity</code> to the writer's level;
the application sees only the checked copy.</p>""",
    "mvp": "examples/mvp/partial_snapshot.cpp",
    "snippets": {
        "repr": {"path": SPEC + "idl/demo_columns.lua", "start": None, "whole": True, "title": "idl/demo_columns.lua"},
        "reader_io": {"path": SPEC + "apps/cloud_checker/io.lua", "start": None, "whole": True,
                      "title": "apps/cloud_checker/io.lua"},
        "deploy": {"path": SPEC + "deploy/partial_snapshot.lua", "start": None, "whole": True,
                   "title": "deploy/partial_snapshot.lua"},
        "setup": {"start": lit("using Setup = cloud_checker::HeightsSetup;"),
                  "end": lit("constexpr std::size_t copied(std::size_t points) {"), "block": True,
                  "title": "what zidl derived"},
        "read": {"start": lit("int check_heights(const zc::idl::Options &options) {"), "block": True,
                 "title": "the checker"},
        "write": {"start": lit("int write_cloud(const zc::idl::Options &options) {"), "block": True,
                  "title": "the writer"},
    },
    "blocks": partial_blocks,
    "seq": {
        "parts": [part("wapp", "writer app (QM)"), part("wio", "Writer"), part("buf", "buffer"),
                  part("rio", "Reader (B)"), part("copy", "private copy"), part("rapp", "checker app (B)")],
        "steps": [
            step("rio", "rio", "setup: kPartialSnapshot",
                 "zidl derived it from the deployment and the checker's <code>io.lua</code>. B is above QM, so the "
                 "checker reads a copy. The channel has a representation of its own, and the checker states "
                 "<code>read</code> and no CRC check, so the copy is partial.",
                 ["mvp:setup", "mvp:reader_io", "mvp:deploy"], ["rio"]),
            step("wapp", "buf", "write the header and the columns",
                 "Through the view <code>Clouds</code>: <code>stamp()</code>, <code>origin_x()</code> (the field x of "
                 "the nested origin), <code>points().resize(1000)</code>, the columns <code>x()</code>, "
                 "<code>y()</code> and <code>z()</code>, no detections, and the source. zidl made the view from the "
                 "representation.", ["mvp:write", "mvp:repr"], ["wapp", "gm", "a_write"]),
            step("wio", "buf", "publish(loan): 49 664 bytes", "The sample is the whole buffer.",
                 ["lib:idl.writer.publish"], ["wio", "a_call"]),
            step("rio", "buf", "take() in place",
                 "The Subscriber takes the sample in place. The library allows it, because the subscriber's "
                 "<code>zero_copy_integrity</code> is QM.", ["lib:idl.reader.take"], ["rio"]),
            step("buf", "copy", "copy the header: 192 B", "<code>copy_read()</code> copies the header first.",
                 ["lib:idl.reader.copy_read"], ["hdr", "copy", "a_hdr"]),
            step("buf", "copy", "copy the heights: 1000 × 4 B",
                 "The count comes from the copied header, not from the writer's buffer, and is at most the capacity, "
                 "4096. So the copy holds what its own count says, whatever the writer does meanwhile.",
                 ["lib:idl.reader.copy_read"], ["colz", "copy", "a_z"]),
            step("rio", "buf", "give the buffer back",
                 "Before the checks: the writer gets its buffer back after two <code>memcpy</code>.",
                 ["lib:idl.reader.take"], ["rio"]),
            step("rio", "copy", "check(copy)",
                 "The generated check: the count of points is at most 4096, and each height is in -1000..1000 m. "
                 "The Reader counts a copy that fails, and gives it to nobody.",
                 ["lib:idl.reader.judge", "mvp:setup"], ["copy"]),
            step("copy", "rapp", "points().z(): 1000 heights",
                 "The application reads the copy through <code>Heights</code>. <code>Heights</code> has no "
                 "<code>x()</code>: code cannot read a column that was not copied.", ["mvp:read"],
                 ["copy", "rapp", "a_use"]),
        ],
    },
    "api": ["zi::Take", "zi::Region", "zi::Reader", "zi::Reader::Taken", "zi::Column", "zi::Writer"],
    "tests": ["idl_columns_read_in_place_and_as_partial_snapshot", "idl_crc32c_and_views_keep_their_bounds"],
    "pitfalls": [
        "Only a representation of its own, such as columns, gives a partial copy. In plain C, a copy holds the whole "
        "struct.",
        "A CRC covers the whole sample: a reader that checks the CRC takes a whole snapshot.",
        "To read one more field, add it to <code>read</code>: zidl then copies its column too, and the view gets its "
        "method.",
    ],
}

# ------------------------------------------------------------------ 16. checks

checks_blocks = {
    "w": 940, "h": 380,
    "groups": [
        group("gw", "speed_writer: developed to ASIL B", 4, 4, 280, 372, "process", "A process of its own."),
        group("gm", "shared", 300, 4, 300, 372, "memory", "The topic's objects."),
        group("gr", "speed_monitor: developed to ASIL B", 616, 4, 320, 372, "process", "A process of its own."),
    ],
    "blocks": [
        block("wapp", "application", 20, 40, 248, 70, "app",
              "Sends a good sample, a speed of 150 m/s, a sample 5 s old, and a good sample. The Writer does not "
              "check what it publishes.", ["mvp:send"], sub="publishes"),
        block("wio", "Writer", 20, 150, 248, 80, "lib",
              "<code>publish()</code> writes the CRC-32C of the sample after it: 32 + 4 bytes.",
              ["lib:idl.writer.publish", "api:zi::crc32c"], sub="adds the CRC"),
        block("raw", "Publisher underneath", 20, 270, 248, 80, "lib",
              "Two faults, made on purpose: a sample changed after its CRC was computed, and a sample without its "
              "CRC.", ["mvp:faults"], sub="two faults"),
        block("pool", "Pool", 316, 150, 268, 80, "pubmem",
              "A <code>WheelSpeed</code> and its CRC: 36 bytes of a 64-byte buffer.", ["api:zd::Layout::Pool"],
              sub="sample · CRC"),
        block("rio", "Reader: the checks", 632, 40, 288, 110, "lib",
              "Before the application sees a sample, the Reader checks its size (36 bytes) and its CRC. Then it runs "
              "the generated <code>check()</code>: the structure, the age against <code>Options::clock</code>, and "
              "the model's ranges.", ["lib:idl.reader.judge", "mvp:setup"], sub="size · CRC · age · range"),
        block("rej", "rejected()", 632, 200, 130, 100, "private",
              "The samples that the Reader gave back unseen, by reason.", ["api:zi::Rejected", "mvp:monitor"],
              sub="by reason"),
        block("rapp", "application", 790, 200, 130, 100, "app", "Gets the samples 1 and 6 only.", ["mvp:monitor"],
              sub="samples 1 and 6"),
    ],
    "arrows": [
        arrow("a_pub", "wapp", "wio", "call", "publish", "The application asks its Writer.", ["mvp:send"]),
        arrow("a_crc", "wio", "pool", "write", "sample + CRC", "The Writer writes the CRC after the sample.",
              ["lib:idl.writer.publish"]),
        arrow("a_fault", "raw", "pool", "write", "", "Bytes that the Writer would not publish.", ["mvp:faults"],
              fs="r", fp=0.3, ts="l", tp=0.85, t="faults"),
        arrow("a_take", "pool", "rio", "read", "take()", "The Reader takes each sample in turn: queue delivery.",
              ["lib:idl.reader.take"], fs="r", fp=0.4, ts="l", tp=0.7),
        arrow("a_count", "rio", "rej", "write", "count", "A sample that fails is given back and counted.",
              ["lib:idl.reader.take"], fs="b", fp=0.25, ts="t", tp=0.5),
        arrow("a_ok", "rio", "rapp", "read", "passed", "Only a sample that passes every check.", ["mvp:monitor"],
              fs="b", fp=0.8, ts="t", tp=0.5),
    ],
}

CHECKS = {
    "id": "checks", "group": GROUP, "title": "Checks before the code sees a sample",
    "lead": "A subscriber states which checks a sample must pass: its age, the model's ranges, a CRC. zidl generates "
            "them. The Reader gives back a sample that fails, unseen, and counts it by reason.",
    "when": "<p>A consumer must not act on a sample that is old, outside its specified range, or changed on its way, "
            "and wants to know how often that happens, without writing the checks for each field by hand.</p>",
    "guarantees": [
        "A sample that fails a check never gets to the application: <code>take()</code> gives it back and goes on "
        "with the next one.",
        "The Reader counts each rejected sample by reason in <code>rejected()</code>: malformed, CRC, age, range.",
        "The Reader always checks the structure: the size, counts within their capacity, bools 0 or 1, keys in "
        "order. It checks the age, the ranges and the CRC when the subscriber states them.",
        "The CRC finds bytes that changed after the Writer computed it, also values that are still in range.",
        "zidl generates the checks from the model: every range and enum code that it states.",
    ],
    "body": """
<p>The deployment puts a CRC on the channel (<code>crc = true</code>). The Writer then writes a CRC-32C
({{API:zi::crc32c|crc32c}}) after each sample, and a buffer holds 36 bytes. The monitor's <code>io.lua</code> states its
checks in <code>validation</code>: <code>max_age = "1s"</code>, <code>range = true</code> and <code>crc = true</code>.
zidl generates them into the setup's <code>check()</code>, field by field, from the model.</p>
<p>Before the application sees a sample, the Reader checks its size, then its CRC, then runs <code>check()</code>: the
structure, the age of the time field against {{API:zi::Options|Options::clock}}, and the model's ranges and enum codes.
The Reader gives back a sample that fails, counts it by reason in {{API:zi::Rejected|rejected()}}, and goes on with the
next sample. The writer in this program also makes two faults through the Publisher under the Writer: a sample changed
after its CRC was computed, and a sample without its CRC.</p>""",
    "mvp": "examples/mvp/checks.cpp",
    "snippets": {
        "reader_io": {"path": SPEC + "apps/speed_monitor/io.lua", "start": None, "whole": True,
                      "title": "apps/speed_monitor/io.lua"},
        "deploy": {"path": SPEC + "deploy/checks.lua", "start": None, "whole": True, "title": "deploy/checks.lua"},
        "setup": {"start": lit("using Setup = speed_monitor::CheckedSpeedsSetup;"),
                  "end": lit('"the CRC, the age and the ranges");'), "title": "what zidl derived"},
        "monitor": {"start": lit("int monitor(const zc::idl::Options &options) {"), "block": True,
                    "title": "the monitor"},
        "send": {"start": lit("const auto send = [&](const demo::WheelSpeed &s) {"), "end": lit("send(old);"),
                 "title": "a good sample, a fast one, an old one"},
        "faults": {"start": lit("// Faults: the library's Publisher"), "end": lit("send(good(6));"),
                   "title": "two faults, then a good sample"},
    },
    "blocks": checks_blocks,
    "seq": {
        "parts": [part("wapp", "writer app"), part("wio", "Writer · Publisher"), part("pool", "pool"),
                  part("rio", "Reader"), part("rapp", "monitor app")],
        "steps": [
            step("wapp", "wio", "publish(1)",
                 "A good sample. The Writer computes the CRC-32C of its 32 bytes and writes it after them.",
                 ["mvp:send", "lib:idl.writer.publish"], ["wapp", "wio", "pool", "a_pub", "a_crc"]),
            step("wapp", "wio", "publish(2): 150 m/s",
                 "The model allows -100..100 m/s. A publisher writes the whole sample: the Writer does not check it.",
                 ["mvp:send"], ["wapp", "a_pub"]),
            step("wapp", "wio", "publish(3): 5 s old", "The stamp is 5 s before now; the monitor allows 1 s.",
                 ["mvp:send"], ["wapp", "a_pub"]),
            step("wio", "pool", "fault: changed after its CRC",
                 "Through the Publisher under the Writer: the sample and its CRC, then a speed changed to 99 m/s. "
                 "99 m/s is in range: only the CRC finds it.", ["mvp:faults"], ["raw", "pool", "a_fault"]),
            step("wio", "pool", "fault: no CRC", "32 bytes instead of 36.", ["mvp:faults"],
                 ["raw", "pool", "a_fault"]),
            step("wapp", "wio", "publish(6)", "A good sample.", ["mvp:faults"], ["wapp", "a_pub", "a_crc"]),
            step("rio", "rapp", "take(): 1 passes",
                 "The size is 36 bytes, the CRC agrees, the sample is younger than 1 s, and every value is in range.",
                 ["lib:idl.reader.take", "lib:idl.reader.judge"], ["pool", "rio", "rapp", "a_take", "a_ok"]),
            step("rio", "rio", "2, 3, 4, 5 fail",
                 "Sample 2 is out of range (<code>kRange</code>), 3 is too old (<code>kAge</code>), 4 has a wrong CRC "
                 "(<code>kCrc</code>), 5 has the wrong size (<code>kMalformed</code>). The Reader gives each back at "
                 "once and counts it, and <code>take()</code> goes on.",
                 ["lib:idl.reader.take", "lib:idl.reader.judge"], ["rio", "rej", "a_take", "a_count"]),
            step("rio", "rapp", "6 passes", "", ["mvp:monitor"], ["rio", "rapp", "a_ok"]),
            note(["rio", "rapp"], "rejected(): 1, 1, 1, 1",
                 "The application reads the counts: what failed, and how often.", ["mvp:monitor"], ["rej"]),
        ],
    },
    "api": ["zi::Verdict", "zi::Rejected", "zi::Reader::rejected", "zi::crc32c", "zi::Options",
            "zi::Writer::publisher"],
    "tests": ["idl_checks_reject_what_breaks_the_model", "idl_crc32c_and_views_keep_their_bounds"],
    "pitfalls": [
        "The Writer does not check what it publishes: to set each field in its range is the publisher's task. The "
        "checks protect the reader.",
        "In place, the Reader checks the shared buffer, and the writer could still change it after the check. A "
        "snapshot, or a transport that seals, closes that gap.",
        "<code>max_age</code> compares the model's time field with <code>Options::clock</code>: writer and reader "
        "must use the same clock.",
        "A CRC check needs <code>crc = true</code> on the channel: zidl refuses it otherwise.",
    ],
}

# ------------------------------------------------------------------ 17. history

history_blocks = {
    "w": 940, "h": 360,
    "groups": [
        group("gw", "mode_writer", 4, 4, 300, 352, "process", "A process of its own."),
        group("gm", "shared", 320, 4, 280, 352, "memory", "The topic's objects."),
        group("gr", "mode_reader: starts after change 5", 616, 4, 320, 352, "process", "A process of its own."),
    ],
    "blocks": [
        block("wapp", "application", 20, 40, 268, 70, "app",
              "Publishes the drive mode when it changes: five changes before the reader starts, and a sixth after.",
              ["mvp:write"], sub="publish 1 … 6"),
        block("wio", "Writer", 20, 150, 268, 80, "lib",
              "Keeps each sample that it publishes, and gives the kept samples to each subscriber that joins later.",
              ["api:zi::Writer", "lib:idl.writer.keep"], sub="kHistory 3 · kWorking 2"),
        block("kept", "history", 20, 270, 268, 70, "private",
              "Copies of the last three samples, oldest first, in the Writer's own memory. They are not in the pool.",
              ["lib:idl.writer.keep"], sub="changes 3, 4, 5"),
        block("slot", "slot 0", 336, 40, 248, 70, "pubmem",
              "The slot's epoch: one more for each subscriber that joins the slot. So the Writer knows that the "
              "subscriber is new.", ["lib:idl.writer.give_history"], sub="epoch: a new subscriber"),
        block("pool", "Pool: 6 buffers", 336, 150, 248, 120, "pubmem",
              "<code>kSubscribers × kGrant + kWorking</code> = 1 × 4 + 2: hold 1 and backlog 3 for the reader, one "
              "loan for the writer, and one more loan for the history.", ["mvp:channel"], sub="1 × 4 + 2"),
        block("rio", "Reader", 632, 150, 288, 80, "lib", "Asks for queue delivery: every change, in order.",
              ["mvp:reader_io", "mvp:read"], sub="queue, backlog 3"),
        block("rapp", "application", 632, 270, 288, 70, "app", "Gets the changes 3, 4 and 5, then 6.",
              ["mvp:read"], sub="3 · 4 · 5 · 6"),
    ],
    "arrows": [
        arrow("a_pub", "wapp", "wio", "call", "publish", "The application asks its Writer.", ["mvp:write"]),
        arrow("a_keep", "wio", "kept", "write", "keep a copy", "Each published sample, in the Writer's own memory.",
              ["lib:idl.writer.keep"]),
        arrow("a_epoch", "slot", "wio", "read", "", "<code>publish()</code> and <code>collect()</code> compare each "
              "serving slot's epoch with the one the Writer gave the history to.", ["lib:idl.writer.give_history"],
              fs="l", fp=0.6, ts="r", tp=0.2, t="epoch"),
        arrow("a_live", "wio", "pool", "write", "publish", "A new sample, to every subscriber.",
              ["lib:idl.writer.publish"], fs="r", fp=0.5, ts="l", tp=0.3),
        arrow("a_give", "kept", "pool", "write", "", "For each kept sample, oldest first: a loan, a copy of the "
              "sample, and <code>publish(loan, size, to)</code> to the new subscriber's slot only.",
              ["lib:idl.writer.give_history"], fs="r", fp=0.4, ts="l", tp=0.85, t="the history"),
        arrow("a_deliver", "pool", "rio", "read", "in order", "Queue delivery: every change, in order.",
              ["mvp:read"], fs="r", fp=0.35, ts="l", tp=0.5),
        arrow("a_use", "rio", "rapp", "read", "change", "The application takes each change.", ["mvp:read"]),
    ],
}

HISTORY = {
    "id": "history", "group": GROUP, "title": "A reader that starts late",
    "lead": "The channel keeps the last N samples. The Writer gives them to each subscriber that joins later, oldest "
            "first, before any new sample.",
    "when": "<p>A state changes rarely, for example the drive mode or a configuration. A process that starts or "
            "restarts later must still know the current value and the last changes, without waiting for the next "
            "one.</p>",
    "guarantees": [
        "A subscriber that joins later gets the last N samples, oldest first, before any sample published after it "
        "joined.",
        "Only new subscribers get the history: the Writer publishes it to their slots only.",
        "The history is in the Writer's own memory: the pool grows by one buffer, for the extra loan, not by N.",
        "Each incarnation is new: a subscriber that restarts gets the history again.",
    ],
    "body": """
<p>The deployment states <code>history = 3</code> on the channel. The Writer then keeps a copy of each sample that it
publishes, the last three, in its own memory, and zidl gives it one more loan (<code>kWorking</code> 2) to publish them
again. The reader asks for queue delivery with a backlog of 3, so that it gets every change in order.</p>
<p>The epoch of a slot changes with each subscriber that joins it. In <code>publish()</code> and
{{API:zi::Writer::collect|collect()}} the Writer compares the epoch of each serving slot with the epoch it last gave the
history to. For a new subscriber it loans a buffer for each kept sample, copies the sample into it, and publishes it to
that slot only, with {{API:zd::Publisher::publish|publish(loan, size, to)}}. A loan can admit another subscriber that
joined meanwhile, so the Writer repeats this until no slot is new.</p>""",
    "mvp": "examples/mvp/history.cpp",
    "snippets": {
        "model": {"path": SPEC + "idl/demo.lua", "start": lit("-- Changes rarely:"),
                  "end": lit("counter = integer { range = {0, 0xFFFFFFFF} },"), "plus": 1,
                  "title": "idl/demo.lua: DriveMode"},
        "reader_io": {"path": SPEC + "apps/mode_reader/io.lua", "start": None, "whole": True,
                      "title": "apps/mode_reader/io.lua"},
        "deploy": {"path": SPEC + "deploy/history.lua", "start": None, "whole": True, "title": "deploy/history.lua"},
        "channel": {"start": lit("using Channel = history::VehicleDriveMode;"),
                    "end": lit("static_assert(Channel::kWorking == 2"), "title": "what zidl derived"},
        "write": {"start": lit("int write_changes(int started, const zc::idl::Options &options) {"), "block": True,
                  "title": "the writer"},
        "read": {"start": lit("int read_changes(int started, const zc::idl::Options &options) {"), "block": True,
                 "title": "the reader, started after the fifth change"},
    },
    "blocks": history_blocks,
    "seq": {
        "parts": [part("wapp", "writer app"), part("wio", "Writer"), part("kept", "history"),
                  part("mem", "pool · slot 0"), part("rio", "Reader"), part("rapp", "reader app")],
        "steps": [
            step("wapp", "wio", "publish 1 … 5",
                 "Nobody reads yet. Each <code>publish()</code> keeps a copy of the sample; the history holds the "
                 "last three: the changes 3, 4 and 5.", ["mvp:write", "lib:idl.writer.publish", "lib:idl.writer.keep"],
                 ["wapp", "wio", "kept", "a_pub", "a_keep"]),
            step("rapp", "rio", "Io(): hello",
                 "The reader starts after the fifth change. Its Reader connects and asks for its slot.",
                 ["mvp:read", "lib:idl.reader.connect"], ["rio", "rapp"]),
            step("wio", "mem", "collect(): admit",
                 "The Writer serves the join. Slot 0 gets a new epoch.", ["mvp:write", "api:zi::Writer::collect"],
                 ["wio", "slot", "a_epoch"]),
            step("kept", "mem", "3, 4, 5 to slot 0",
                 "The epoch of slot 0 is not the one that the Writer gave the history to: a new subscriber. For each "
                 "kept sample, oldest first, the Writer loans a buffer, copies the sample into it, and publishes it to "
                 "slot 0 only.", ["lib:idl.writer.give_history"], ["kept", "pool", "slot", "a_give"]),
            note(["wio", "mem"], "until no subscriber is new",
                 "A loan can admit a subscriber that joined meanwhile. The Writer then gives the history to it in one "
                 "more round: no subscriber gets a sample before the history.", ["lib:idl.writer.give_history"],
                 ["wio"]),
            step("wapp", "wio", "publish 6",
                 "The Writer gives the history to new subscribers first (none now), keeps 6, and publishes it to "
                 "every subscriber.", ["mvp:write", "lib:idl.writer.publish"], ["wapp", "wio", "a_pub", "a_live"]),
            step("mem", "rio", "3, 4, 5, 6", "Queue delivery: the reader takes the changes in order.", ["mvp:read"],
                 ["pool", "rio", "rapp", "a_deliver", "a_use"]),
        ],
    },
    "api": ["zi::Writer::collect", "zi::Writer::publish", "zi::Reader", "zi::Options"],
    "tests": ["idl_history_reaches_a_late_subscriber",
              "idl_history_comes_first_for_a_subscriber_admitted_while_it_is_given"],
    "pitfalls": [
        "With latest delivery a subscriber keeps only the newest sample, so it gets only the newest kept sample. To "
        "get all of them, ask for queue delivery with a backlog of at least <code>history</code>.",
        "The Writer serves joins when it loans or collects. A Writer that publishes rarely must call "
        "<code>collect()</code> from time to time, or a late reader waits for the next sample.",
    ],
}

# ------------------------------------------------------------------ 18. slot_table

slot_blocks = {
    "w": 940, "h": 510,
    "groups": [
        group("gb", "build time", 4, 4, 932, 196, "build",
              "CMake runs zidl for deployment slot_table: <code>zc_idl_generate()</code>.", ["doc:cmake.idl_mvps"]),
        group("gw", "speed_writer", 4, 216, 300, 290, "process", "A process of its own."),
        group("gm", "the topic's memory", 320, 352, 280, 154, "memory", "Sealed memfds."),
        group("gr", "a process under another uid", 616, 216, 320, 290, "process",
              "The reader of this program: it runs under the uid of the user who runs the program, which is not in "
              "the slot table."),
    ],
    "blocks": [
        block("dep", "deploy/slot_table.lua", 110, 34, 260, 62, "build",
              "In this vehicle, speed_reader runs under uid 61002.", ["mvp:deploy"], sub="speed_reader: uid 61002"),
        block("zidl", "zidl", 450, 34, 220, 62, "build", "Derives the slot table of each channel from the deployment.",
              ["doc:zidl.cli"], sub="check · generate"),
        block("table", "kSlotTable", 20, 124, 268, 62, "build",
              "In <code>channels.hpp</code>: uid 61002 may join, in slot 0. The Writer's rule admits the uids of this "
              "table.", ["mvp:table"], sub="uid 61002 → slot 0"),
        block("kslot", "kSlot", 632, 124, 288, 62, "build",
              "In the setup of speed_reader's Reader: <code>kSlot</code> 0, the slot that its hello asks for.",
              ["mvp:table"], sub="slot 0"),
        block("wio", "Writer: the access rule", 20, 252, 268, 100, "lib",
              "Its TopicServer calls <code>Writer::allow</code> for each hello. It admits a peer whose uid is in the "
              "slot table, and, with <code>Options::same_user</code>, a peer of this user.",
              ["lib:idl.writer.allow", "lib:server.welcome"], sub="allow(peer uid)"),
        block("wapp", "application", 20, 400, 268, 80, "app", "Publishes a wheel speed when the reader is admitted.",
              ["mvp:run"], sub="collect · publish"),
        block("cred", "SO_PEERCRED", 336, 256, 248, 62, "kernel",
              "The kernel gives the uid of the process at the other end of the socket: a process cannot claim "
              "another uid.", ["lib:server.welcome"], sub="the peer's uid"),
        block("objs", "block · pool · mailbox", 336, 388, 248, 100, "pubmem",
              "The topic's objects. The server sends their file descriptors only to an admitted process: a refused "
              "process cannot map them.", ["lib:server.welcome"], sub="sent only when admitted"),
        block("rio", "Reader: slot 0", 632, 252, 288, 100, "lib",
              "Asks for slot 0 in its hello. Refused: <code>ok()</code> is false, <code>status()</code> is "
              "<code>kDenied</code>.", ["mvp:read", "lib:idl.reader.connect"], sub="hello · kDenied"),
        block("rapp", "application", 632, 400, 288, 80, "app",
              "Says which end failed, and why: <code>speed_in: access denied</code>.", ["mvp:read"],
              sub="io.error()"),
    ],
    "arrows": [
        arrow("f_in", "dep", "zidl", "flow", "reads", "zidl reads every spec file.", ["doc:zidl.cli"]),
        arrow("f_gen", "zidl", "table", "flow", "", "Into <code>channels.hpp</code>.", ["doc:zidl.cmake"],
              fs="b", fp=0.1, ts="t", tp=0.9, t="generates"),
        arrow("f_gen2", "zidl", "kslot", "flow", "", "Into <code>speed_reader/io.hpp</code>.", ["doc:zidl.cmake"],
              fs="b", fp=0.9, ts="t", tp=0.2, t="generates"),
        arrow("f_rule", "table", "wio", "flow", "", "The uids that the Writer's rule admits.",
              ["mvp:table", "lib:idl.writer.allow"], t="kSlotTable"),
        arrow("f_slot", "kslot", "rio", "flow", "", "The slot that the Reader asks for.", ["mvp:table"],
              fs="b", fp=0.85, ts="t", tp=0.85, t="kSlot"),
        arrow("a_hello", "rio", "cred", "signal", "hello: slot 0", "Over the topic's Unix socket.",
              ["lib:idl.reader.connect"], fs="l", fp=0.25, ts="r", tp=0.4),
        arrow("a_uid", "cred", "wio", "read", "uid", "The server asks the kernel who the peer is.",
              ["lib:server.welcome"], fs="l", fp=0.4, ts="r", tp=0.2),
        arrow("a_deny", "wio", "rio", "signal", "kDenied: nothing else", "The refusal. No file descriptor.",
              ["lib:server.welcome"], fs="r", fp=0.85, ts="l", tp=0.85),
        arrow("a_fds", "objs", "rio", "flow", "", "Only for an admitted process: the publisher's block and the pool, "
              "read-only, and its mailbox.", ["lib:server.welcome"], fs="r", fp=0.2, ts="b", tp=0.1,
              t="file descriptors"),
        arrow("a_pub", "wapp", "objs", "write", "sample", "Once a subscriber is admitted.", ["mvp:run"]),
    ],
}

SLOT_TABLE = {
    "id": "slot_table", "group": GROUP, "title": "Only the processes of the slot table",
    "lead": "The deployment gives each process a uid. zidl derives which uid may join which channel, and in which "
            "slot. The Writer admits only those uids, before a subscriber gets any memory.",
    "when": "<p>Only the processes that the system integrator planned may read a channel. Another process, faulty or "
            "not, must not take a slot, hold buffers, or read the data.</p>",
    "guarantees": [
        "A process whose uid is not in the slot table is refused in the handshake, before the server maps or sends "
        "anything: it gets no file descriptor of the topic.",
        "The uid comes from the kernel (<code>SO_PEERCRED</code>), not from the message.",
        "Each generated Reader asks for the slot that the table gives to its process.",
        "A refusal is reported: <code>Io::ok()</code> is false, and <code>Io::error()</code> names the end and the "
        "reason.",
        "zidl generates the table from the deployment, together with the Config and the reports: they always agree.",
    ],
    "body": """
<p>The deployment gives each process a uid. From it zidl derives the slot table of each channel: which uid may join,
and in which slot ({{API:zi::SlotByUid|SlotByUid}}). The Writer gives its {{API:zp::TopicServer}} an access rule,
{{API:zp::TopicServer::Options|Options::allow}}, that admits only those uids. Each generated Reader asks for the slot
of its process.</p>
<p>The server applies the rule to the uid that the kernel gives for the peer's socket. It does this before it maps the
subscriber's block, and before it sends the publisher's block, the pool and the mailbox. A refused process gets
{{API:zp::Handshake|Handshake::kDenied}} and nothing else. In this program all processes run under one user, whose uid
is not in the table, so the reader is refused. {{API:zi::Options|Options::same_user}}, the setting for tests, also
admits that user: then the reader gets its sample.</p>""",
    "mvp": "examples/mvp/slot_table.cpp",
    "snippets": {
        "deploy": {"path": SPEC + "deploy/slot_table.lua", "start": None, "whole": True,
                   "title": "deploy/slot_table.lua"},
        "table": {"start": lit("using Channel = slot_table::ChassisWheelSpeed;"),
                  "end": lit("static_assert(speed_reader::SpeedInSetup::kSlot == 0"), "title": "what zidl derived"},
        "read": {"start": lit("int read_speed(const zc::idl::Options &options) {"), "block": True,
                 "title": "the reader"},
        "run": {"start": lit("int run(const zc::idl::Options &options) {"), "block": True, "comments": True,
                "title": "the writer serves the reader"},
        "main": {"start": lit("int main() {"), "block": True, "title": "the slot table only, then this user too"},
    },
    "blocks": slot_blocks,
    "seq": {
        "parts": [part("zidl", "zidl (build)"), part("wio", "Writer · TopicServer"), part("kern", "kernel"),
                  part("rio", "Reader"), part("rapp", "reader app")],
        "steps": [
            step("zidl", "zidl", "generate slot_table",
                 "From the deployment: speed_reader runs under uid 61002 and reads the channel, in slot 0. "
                 "<code>channels.hpp</code> gets <code>kSlotTable</code>, and the reader's setup gets "
                 "<code>kSlot</code> 0.", ["mvp:deploy", "mvp:table"],
                 ["dep", "zidl", "table", "kslot", "f_in", "f_gen", "f_gen2", "f_slot", "f_rule"]),
            step("rio", "wio", "hello: slot 0",
                 "The Reader connects to the Writer's socket and asks for slot 0. It runs under the uid of the user who "
                 "runs the program.", ["lib:idl.reader.connect", "mvp:read"], ["rio", "a_hello"]),
            step("wio", "kern", "SO_PEERCRED", "The server asks the kernel who the peer is: its pid, uid and gid.",
                 ["lib:server.welcome"], ["cred", "a_uid"]),
            step("wio", "wio", "allow(uid): not in the table",
                 "<code>Writer::allow</code> admits only the uids of <code>kSlotTable</code>, and this uid is not "
                 "one of them.", ["lib:idl.writer.allow"], ["wio"]),
            step("wio", "rio", "kDenied",
                 "The server refuses before it maps or sends anything: the reader gets no file descriptor and cannot "
                 "map the pool.", ["lib:server.welcome"], ["wio", "rio", "a_deny"]),
            step("rio", "rapp", "ok() is false",
                 "<code>Io::error()</code> says which end failed, and why: <code>speed_in: access denied</code>.",
                 ["mvp:read"], ["rio", "rapp"]),
            note(["wio", "rio"], "with Options::same_user",
                 "The setting for tests: the rule also admits this user, in any slot. The reader then gets the "
                 "publisher's block, the pool and its mailbox, joins slot 0, and reads the speed.",
                 ["mvp:main", "lib:idl.writer.allow"], ["objs", "a_fds", "wapp", "a_pub"]),
        ],
    },
    "api": ["zi::SlotByUid", "zi::Options", "zp::TopicServer::Options", "zp::Handshake", "zi::Reader::status"],
    "tests": ["idl_slot_table_refuses_other_uids",
              ("posix_a_subscriber_of_another_layout_type_or_beyond_the_slots_is_refused",
               "shows the refusals of the handshake that the rule is a part of")],
    "pitfalls": [
        "<code>Options::same_user</code> admits each process of this user, to any slot: only for tests and "
        "development.",
        "The rule sees the uid, not the slot that a client asks for. Code that zidl did not generate, under an "
        "admitted uid, can take the slot of another admitted uid; that uid's Reader is then refused with "
        "<code>kNoSlot</code>.",
        "Each process needs a uid of its own: zidl refuses two processes with one uid, because the rule could not "
        "tell them apart.",
    ],
}

# ------------------------------------------------------------------ 19. deployments

def _program(prefix, x0, premium):
    """The blocks and arrows of one build of deployments.cpp, in the group that starts at x0."""
    blocks = [
        block(prefix + "state", "vehicle_state", x0 + 10, 182, 140, 200, "lib",
              "<code>vehicle_state::Io</code>. <code>speed_out</code> is a Writer. <code>mode_out</code> is "
              + ("a Writer too." if premium else
                 "an <code>UnconnectedWriter</code>: <code>ok()</code>, not <code>connected()</code>, and its "
                 "<code>loan()</code> is empty."),
              ["lib:idl.unconnected_writer" if not premium else "api:zi::Writer", "mvp:publish"],
              sub="2 Writers" if premium else "Writer · unconnected"),
        block(prefix + "speed", "wheel_speed", x0 + 164, 190, 122, 56, "pubmem",
              "The channel <code>chassis/wheel_speed</code>, in shared memory.",
              ["mvp:premium" if premium else "mvp:base"], sub="shared memory"),
        block(prefix + "mode", "drive_mode", x0 + 164, 262, 122, 56, "pubmem" if premium else "spare",
              "The channel <code>vehicle/drive_mode</code>, in shared memory." if premium else
              "The deployment declares no channel <code>vehicle/drive_mode</code>: the ends that name it are "
              "unconnected.", ["mvp:premium" if premium else "mvp:base"],
              sub="shared memory" if premium else "not declared"),
        block(prefix + "dash", "dashboard", x0 + 300, 182, 140, 200, "lib",
              "<code>dashboard::Io</code>. <code>speed_shown</code> is a Reader. <code>mode_shown</code> is "
              + ("a Reader too." if premium else
                 "an <code>UnconnectedReader</code>: its <code>take()</code> is empty."),
              ["lib:idl.unconnected_reader" if not premium else "api:zi::Reader", "mvp:show"],
              sub="2 Readers" if premium else "Reader · unconnected"),
    ]
    arrows = [
        arrow(prefix + "w1", prefix + "state", prefix + "speed", "write", "", "The wheel speeds.", ["mvp:publish"],
              fs="r", fp=0.18, ts="l", tp=0.5, t="speeds"),
        arrow(prefix + "r1", prefix + "speed", prefix + "dash", "read", "", "The wheel speeds.", ["mvp:show"],
              fs="r", fp=0.5, ts="l", tp=0.18, t="speeds"),
    ]
    if premium:
        blocks.append(block(prefix + "log", "log:drive_mode", x0 + 164, 334, 122, 56, "spare",
                            "<code>log:vehicle/drive_mode</code>: the drive mode as protobuf, over gRPC to the data "
                            "logger. A placeholder: zidl checks it, and no code sends it yet.", ["mvp:premium"],
                            sub="placeholder"))
        arrows += [
            arrow(prefix + "w2", prefix + "state", prefix + "mode", "write", "", "The drive mode.", ["mvp:publish"],
                  fs="r", fp=0.54, ts="l", tp=0.5, t="modes"),
            arrow(prefix + "r2", prefix + "mode", prefix + "dash", "read", "", "The drive mode.", ["mvp:show"],
                  fs="r", fp=0.5, ts="l", tp=0.54, t="modes"),
        ]
    return blocks, arrows


_base_blocks, _base_arrows = _program("b_", 4, False)
_prem_blocks, _prem_arrows = _program("p_", 480, True)

deployments_blocks = {
    "w": 940, "h": 440,
    "groups": [
        group("gb", "build time", 4, 4, 932, 124, "build",
              "CMake builds <code>deployments.cpp</code> twice, each time with the headers of one deployment.",
              ["doc:cmake.idl_mvps"]),
        group("g1", "built for base", 4, 146, 456, 290, "process", "The program <code>mvp_deployments_base</code>."),
        group("g2", "built for premium", 480, 146, 456, 290, "process",
              "The program <code>mvp_deployments_premium</code>."),
    ],
    "blocks": [
        block("dbase", "deploy/base.lua", 20, 38, 260, 72, "build",
              "A vehicle without drive modes: only the wheel speeds.", ["mvp:base"], sub="wheel speeds"),
        block("src", "deployments.cpp", 340, 38, 260, 72, "app",
              "One source file, without <code>#if</code>. It includes <code>vehicle_state/io.hpp</code> and "
              "<code>dashboard/io.hpp</code>.", ["mvp:show", "mvp:publish"], sub="one source"),
        block("dprem", "deploy/premium.lua", 660, 38, 260, 72, "build",
              "The wheel speeds, the drive mode, and the drive mode to the data logger.", ["mvp:premium"],
              sub="+ drive mode · logger"),
    ] + _base_blocks + _prem_blocks,
    "arrows": [
        arrow("f_b", "dbase", "g1", "flow", "", "zidl generates the headers of base.", ["mvp:base"],
              fs="b", fp=0.5, ts="t", tp=0.3, t="zidl"),
        arrow("f_p", "dprem", "g2", "flow", "", "zidl generates the headers of premium.", ["mvp:premium"],
              fs="b", fp=0.5, ts="t", tp=0.7, t="zidl"),
        arrow("f_s1", "src", "g1", "flow", "", "Compiled with the headers of base.", ["doc:cmake.idl_mvps"],
              fs="b", fp=0.25, ts="t", tp=0.8, t="compiled"),
        arrow("f_s2", "src", "g2", "flow", "", "Compiled with the headers of premium.", ["doc:cmake.idl_mvps"],
              fs="b", fp=0.75, ts="t", tp=0.2, t="compiled"),
    ] + _base_arrows + _prem_arrows,
}

DEPLOYMENTS = {
    "id": "deployments", "group": GROUP, "title": "One program for every deployment",
    "lead": "The same source builds for every deployment. An end that a deployment does not connect stays a member of "
            "<code>Io</code>: it compiles, it is <code>ok()</code>, and it carries nothing.",
    "when": "<p>One application runs in several vehicle variants or test setups, which have different channels. The "
            "code must not change from one to the other, and must not need <code>#if</code>.</p>",
    "guarantees": [
        "One source builds for every deployment, without <code>#if</code>: each build includes the headers that zidl "
        "generated for its deployment.",
        "An end that a deployment does not connect stays a member of <code>Io</code>, with the same calls: it is "
        "<code>ok()</code>, not <code>connected()</code>, and it gives no loan and no sample.",
        "zidl's report lists each unconnected end of a deployment, and why: nothing is missing without notice.",
        "zidl checks a placeholder channel, for example protobuf to the data logger, against the model and its "
        "transport now. Its code can come later, with no change in the app.",
        "<code>Io::kDeployment</code> names the deployment that a program was built for.",
    ],
    "body": """
<p>An app's <code>io.lua</code> names channels. A deployment declares them, each on a transport, or leaves them out.
zidl generates the <code>Io</code> of each app for each deployment. An end whose channel is on zec_direct becomes a
{{API:zi::Writer}} or a {{API:zi::Reader}}. An end whose channel the deployment does not declare, or puts on a
placeholder transport, becomes an {{API:zi::UnconnectedWriter}} or an {{API:zi::UnconnectedReader}}.</p>
<p>These have the calls of the connected ends, so the same code compiles: <code>loan()</code> gives an empty loan,
<code>take()</code> gives nothing, and <code>connected()</code> is false. CMake builds <code>deployments.cpp</code> for
<code>base</code>, a vehicle without drive modes, and for <code>premium</code>, which has them and also sends them to
the data logger, a placeholder.</p>""",
    "mvp": "examples/mvp/deployments.cpp",
    "targets": ["mvp_deployments_base", "mvp_deployments_premium"],
    "ctest": "mvp_deployments",
    "snippets": {
        "state_io": {"path": SPEC + "apps/vehicle_state/io.lua", "start": None, "whole": True,
                     "title": "apps/vehicle_state/io.lua"},
        "dash_io": {"path": SPEC + "apps/dashboard/io.lua", "start": None, "whole": True,
                    "title": "apps/dashboard/io.lua"},
        "base": {"path": SPEC + "deploy/base.lua", "start": None, "whole": True, "title": "deploy/base.lua"},
        "premium": {"path": SPEC + "deploy/premium.lua", "start": None, "whole": True, "title": "deploy/premium.lua"},
        "show": {"start": lit("int show(const zc::idl::Options &options) {"), "block": True,
                 "title": "the dashboard: the same code for both"},
        "publish": {"start": lit("int publish_state(pid_t dashboard_pid, const zc::idl::Options &options) {"),
                    "block": True, "comments": True, "title": "the vehicle state: the same code for both"},
    },
    "blocks": deployments_blocks,
    "seq": {
        "parts": [part("zidl", "zidl (build)"), part("cc", "compiler"), part("base", "built for base"),
                  part("prem", "built for premium")],
        "steps": [
            step("zidl", "zidl", "generate base",
                 "base declares no channel <code>vehicle/drive_mode</code>. zidl makes <code>mode_out</code> an "
                 "<code>UnconnectedWriter</code> and <code>mode_shown</code> an <code>UnconnectedReader</code>, and "
                 "its report lists them: not connected, base declares no channel of that name.",
                 ["mvp:base", "mvp:state_io", "mvp:dash_io"], ["dbase", "f_b", "b_mode"]),
            step("zidl", "zidl", "generate premium",
                 "The four ends are connected. The drive mode also goes to <code>log:vehicle/drive_mode</code>, a "
                 "placeholder: checked, and not generated.", ["mvp:premium"], ["dprem", "f_p", "p_mode", "p_log"]),
            step("cc", "cc", "deployments.cpp, twice",
                 "The same source with the headers of each deployment: <code>mvp_deployments_base</code> and "
                 "<code>mvp_deployments_premium</code>.", ["doc:cmake.idl_mvps", "mvp:show"],
                 ["src", "f_s1", "f_s2"]),
            step("base", "base", "the wheel speeds",
                 "The speeds go through shared memory, as in each deployment that declares them.",
                 ["mvp:publish", "mvp:show"], ["b_state", "b_speed", "b_dash", "b_w1", "b_r1"]),
            step("base", "base", "mode_out.loan(): empty",
                 "The publishing loop is the same in both programs. The loan of an unconnected end is empty, so the "
                 "program writes no mode.", ["mvp:publish", "lib:idl.unconnected_writer"], ["b_state", "b_mode"]),
            step("base", "base", "mode_shown: not connected",
                 "The dashboard asks <code>connected()</code> and takes nothing. It prints: base: 13.9 m/s, drive "
                 "mode not in this vehicle.", ["mvp:show", "lib:idl.unconnected_reader"], ["b_dash", "b_mode"]),
            step("prem", "prem", "speeds and modes",
                 "Both channels are connected. It prints: premium: 13.9 m/s, drive mode assisted.",
                 ["mvp:show", "mvp:publish"],
                 ["p_state", "p_speed", "p_mode", "p_dash", "p_w1", "p_r1", "p_w2", "p_r2"]),
            note(["prem"], "the logger: a placeholder",
                 "zidl checked <code>log:vehicle/drive_mode</code> against the model and its transport, gRPC, and "
                 "generated no code for it: nothing goes to the logger yet. When its code comes, the app does not "
                 "change.", ["mvp:premium"], ["p_log"]),
        ],
    },
    "api": ["zi::UnconnectedWriter", "zi::UnconnectedReader", "zi::Writer::connected", "zi::Reader::connected"],
    "tests": ["idl_unconnected_and_placeholder_ends_do_nothing"],
    "pitfalls": [
        "An unconnected end is quiet: ask <code>connected()</code> where the code must know, and read zidl's report, "
        "which lists each unconnected end of a deployment.",
        "<code>wait_for()</code> of an <code>UnconnectedReader</code> sleeps for its whole timeout: ask "
        "<code>connected()</code> first, or use <code>take()</code>.",
        "Each deployment has its own generated headers: build the program once for each deployment, each with its "
        "own <code>zc_idl_generate()</code> target.",
    ],
}

USECASES = [TYPED, VARIABLE_SIZE, MIXED_INTEGRITY, PARTIAL_SNAPSHOT, CHECKS, HISTORY, SLOT_TABLE, DEPLOYMENTS]
