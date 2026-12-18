"""Use cases 1 to 5: moving samples (threads, sleeping, processes, latest delivery, addressing)."""
from diagrams import (add, arrow, block, drop, group, lit, note, part, patch, processes, step, threads)

GROUP = "Moving samples"


def cfg_snippet(title="the topic's Config"):
    return {"start": lit("struct Cfg {"), "block": True, "comments": True, "title": title}


# ------------------------------------------------------------------ 1. threads

threads_blocks = threads()
patch(threads_blocks, "papp", code=["mvp:publish"])
patch(threads_blocks, "sapp", code=["mvp:take", "mvp:read"])
patch(threads_blocks, "pub", code=["mvp:setup", "api:zd::Publisher"])
patch(threads_blocks, "sub", code=["mvp:subscribe", "api:zd::Subscriber"])
patch(threads_blocks, "mailbox", d="<b>Mailbox</b>: constructed for every subscriber incarnation, unused here: this "
      "subscriber asked for queue delivery.")

THREADS = {
    "id": "threads", "group": GROUP, "title": "Threads of one process",
    "lead": "A publisher thread and a subscriber thread share a topic through a LocalDomain; the subscriber reads "
            "the publisher's buffer in place.",
    "when": "<p>Producer and consumer live in one process, for example a driver thread and a processing thread, and "
            "the sample should not be copied on its way.</p>",
    "guarantees": [
        "Zero copy: <code>Sample::data()</code> points into the very buffer the publisher wrote.",
        "Queue delivery: samples arrive in publish order; every loss is counted, for the subscriber and for the "
        "publisher.",
        "The publisher never waits: a subscriber that holds its whole grant only loses samples itself.",
        "Nothing is allocated on the data path; all sizes are fixed by the Config at compile time.",
    ],
    "body": """
<p>Everything about a topic is fixed at compile time in a <i>Config</i>: the number of subscriber slots, the
<i>grant</i> (how many samples one subscriber may hold at once), how many loans the publisher may hold, the ring size
and the buffer size. The pool is sized so that no subscriber can starve the publisher
({{API:zd::Traits::kIsolationMinimum|kIsolationMinimum}}).</p>
<p>A {{API:zd::LocalDomain}} owns the topic's memory for threads of one process and is the rendezvous between them:
<code>publisher()</code> makes the publisher, and <code>subscribe()</code> a subscriber in the lowest free slot;
<code>subscribe(slot)</code> asks for a particular slot instead. The subscriber joins
as soon as the publisher's thread calls <code>collect()</code> or <code>loan()</code>.</p>
<p>Publishing takes three steps: <code>loan()</code> lends a buffer, the application writes the sample into it, and
<code>publish()</code> hands it to every joined subscriber. A subscriber's <code>take()</code> returns a
<code>Sample</code> that points into that same buffer; when the <code>Sample</code> is destroyed the buffer goes back,
and the publisher reuses it once every subscriber that got it has given it back.</p>""",
    "mvp": "examples/mvp/threads.cpp",
    "snippets": {
        "config": cfg_snippet(),
        "setup": {"start": lit("zd::LocalDomain<Cfg> domain("), "end": lit("bool in_order = true;"),
                  "title": "the domain and the publisher"},
        "subscribe": {"start": lit("zd::Subscriber<Cfg> sub = domain.subscribe();"),
                      "end": lit("std::uint32_t last = 0;"), "title": "the subscriber thread takes a free slot"},
        "read": {"start": lit("auto read = [&](const zd::Subscriber<Cfg>::Sample &sample) {"), "block": True,
                 "title": "reading in place"},
        "take": {"start": lit("while (!done.load()) {"), "end": lit("while (auto sample = sub.take()) // what was"),
                 "plus": 1, "title": "the take loop"},
        "join": {"start": lit("while (pub.serving() == 0)"), "end": lit("pub.collect();"),
                 "title": "the publisher admits the subscriber"},
        "publish": {"start": lit("for (std::uint32_t i = 1; i <= 1000; ++i) {"), "block": True,
                    "title": "loan, write, publish"},
    },
    "blocks": threads_blocks,
    "seq": {
        "parts": [part("papp", "publisher app"), part("pub", "Publisher"), part("dom", "LocalDomain"),
                  part("mem", "shared objects"), part("sub", "Subscriber"), part("sapp", "subscriber app")],
        "steps": [
            note(["dom"], "objects constructed",
                 "The <code>LocalDomain</code> constructs the publisher's block and the pool in page-aligned memory "
                 "and stamps their tags.", ["mvp:setup", "lib:layout.construct"], ["pool", "pblock"]),
            step("papp", "pub", "domain.publisher()",
                 "The publisher checks both tags, writes its integrity, type id and topic into the header, bumps the "
                 "incarnation, closes every slot and fills its free list; then it marks the header ready.",
                 ["mvp:setup", "lib:publisher.ctor"], ["papp", "pub", "pblock"]),
            step("sapp", "dom", "domain.subscribe()",
                 "Claims the lowest free slot, here slot 0, and constructs a fresh SubscriberBlock and Mailbox for "
                 "this incarnation. The subscriber writes its options (queue delivery, no wakeups) into its block and "
                 "waits for its epoch.",
                 ["mvp:subscribe", "lib:domain.subscribe_any", "lib:domain.incarnation", "lib:subscription.start"],
                 ["sapp", "sub", "sblock", "mailbox"]),
            step("papp", "pub", "collect() until serving",
                 "The publisher's thread drives the join: every <code>collect()</code> serves the domain and admits "
                 "subscribers that joined.", ["mvp:join", "lib:publisher.collect"], ["papp", "pub", "a_call"]),
            step("pub", "dom", "serve(): attach slot 0",
                 "<code>LocalDomain::serve()</code> runs in the publisher's thread. It attaches the subscriber's two "
                 "objects to slot 0: <code>attach()</code> checks their tags and opens the slot with a new epoch, "
                 "which the domain hands to the subscriber.",
                 ["lib:domain.serve", "lib:publisher.attach", "lib:membership.open"], ["pub", "pblock"]),
            step("sub", "mem", "join_epoch = epoch",
                 "The subscriber quotes the epoch in its own block, with a release store.",
                 ["lib:subscription.join"], ["sub", "sblock"]),
            step("pub", "mem", "status = serving",
                 "<code>collect()</code> sees the quoted epoch, checks the delivery the subscriber asked for, and "
                 "writes <i>serving</i> into the channel's status word; <code>serving()</code> now has bit 0.",
                 ["lib:membership.admit"], ["pub", "sblock", "pblock", "a_reap"]),
            step("papp", "pub", "loan()",
                 "A free buffer from the FIFO free list, with a new generation. <code>loan()</code> first takes back "
                 "the returns of channels that hold at least <code>kReapBatch</code> descriptors.",
                 ["mvp:publish", "lib:publisher.loan", "lib:ledger.lend"], ["papp", "pub", "a_call"]),
            step("papp", "mem", "write the sample in place",
                 "<code>memcpy</code> into <code>loan.data()</code>: the sample is produced in the buffer that "
                 "subscribers will read.", ["mvp:publish"], ["papp", "pool", "a_write"]),
            step("papp", "pub", "publish(loan, 4)",
                 "Checks the loan (owner, buffer id, generation) and the size, then delivers to every serving "
                 "subscriber in the mask. A refused call leaves the loan with the caller.",
                 ["lib:publisher.publish"], ["papp", "pub", "a_call"]),
            step("pub", "mem", "post descriptor",
                 "<code>ChannelTx::deliver()</code>: if the subscriber has grant left, the descriptor is written and "
                 "exposed on the avail ring. Its tag carries how many samples were not posted before it, so the "
                 "subscriber can count its losses.", ["lib:channel.deliver"], ["pub", "pblock", "a_post"]),
            step("sapp", "sub", "take()", "Returns a <code>Sample</code>, or nothing.",
                 ["mvp:take", "lib:subscriber.take"], ["sapp", "sub", "a_take"]),
            step("mem", "sub", "next descriptor",
                 "<code>RxRing::take()</code> reads the avail index, then the descriptor, and refuses one it was "
                 "given before. <code>Layout::buffer_of()</code> accepts only an offset and length inside one buffer "
                 "of the pool.", ["lib:subscriber.take_raw", "lib:layout.buffer_of"], ["pblock", "sub", "a_desc"]),
            step("mem", "sapp", "read the sample in place",
                 "<code>sample.data()</code> points into the pool: no copy.", ["mvp:read"], ["pool", "sapp", "a_read"]),
            step("sapp", "sub", "~Sample()",
                 "The sample goes out of scope: its descriptor is written to the used ring, in the subscriber's own "
                 "block.", ["lib:subscriber.release", "lib:rx.give_back"], ["sapp", "sub", "sblock", "a_ret"]),
            step("mem", "pub", "take returns",
                 "On a later <code>loan()</code> or <code>collect()</code> the publisher reads the used ring, checks "
                 "each descriptor against what this channel holds, and frees a buffer when its last holder gave it "
                 "back.", ["lib:channel.collect_returns", "lib:ledger.drop_holder"], ["pub", "sblock", "a_reap"]),
        ],
    },
    "api": ["zd::LocalDomain", "zd::LocalDomain::publisher", "zd::LocalDomain::subscribe", "zd::Publisher::loan",
            "zd::Publisher::publish", "zd::Publisher::collect", "zd::Publisher::serving", "zd::Publisher::Loan",
            "zd::Subscriber::take", "zd::Subscriber::Sample", "zd::Subscriber::stats", "zd::Traits"],
    "tests": ["direct_every_subscriber_reads_the_publishers_own_buffer",
              "direct_a_subscriber_without_a_slot_gets_the_lowest_free_one",
              "threads_subscribers_asking_for_any_slot_at_once_get_distinct_slots",
              "threads_queue_subscribers_get_samples_intact_in_order_and_accounted",
              "direct_loans_are_move_only_and_come_back_when_dropped",
              "direct_misuse_is_refused_and_counted_never_executed"],
    "pitfalls": [
        "All methods of a publisher, and its loans, belong to one thread; so do a subscriber and its samples.",
        "With <code>subscribe()</code> the slot is whichever is free: when the publisher addresses subscribers by "
        "slot (<code>publish(…, to)</code>), pin them with <code>subscribe(slot)</code>, or read "
        "<code>sub.slot()</code>.",
        "A queue subscriber that does not keep up loses samples once it holds its whole grant (here 4): the "
        "publisher never waits. The MVP publishes every 10 µs so that the reader keeps up; check "
        "<code>stats().skipped</code>.",
        "Publishers and subscribers cannot be moved: create them in place. <code>auto pub = "
        "domain.publisher();</code> relies on C++17's guaranteed copy elision.",
        "Destroy every publisher and subscriber before their <code>LocalDomain</code>.",
    ],
}

# ------------------------------------------------------------------ 2. wait_for

wait_blocks = threads()
drop(wait_blocks, "mailbox")
add(wait_blocks,
    block("futex", "futex (kernel)", 374, 304, 192, 56, "kernel",
          "The kernel's wait queue for the channel's wake word, which lives in the publisher's block. The "
          "subscriber waits on the word; the publisher bumps it and wakes the waiters.",
          ["lib:futex.wait", "lib:futex.wake"], sub="wait queue of the wake word"),
    arrow("a_sleep", "sub", "sblock", "write", "sleeping = 1",
          "Before it may block, the subscriber announces it in its own block.", ["lib:wake.sleep"],
          fs="l", fp=0.6, ts="r", tp=0.8),
    arrow("a_peek", "sblock", "pub", "read", "sleeping?",
          "After delivering, the publisher reads the flag of each subscriber that allows wakeups.",
          ["lib:wake.wake"], fs="l", fp=0.8, ts="r", tp=0.6),
    arrow("a_fwait", "sub", "futex", "signal", "futex_wait",
          "Sleeps until the wake word changes, at most until the timeout.", ["lib:futex.wait"]),
    arrow("a_fwake", "pub", "futex", "signal", "futex_wake_all",
          "Bumps the wake word and wakes the sleeping subscriber.", ["lib:wake.wake", "lib:futex.wake"]))
patch(wait_blocks, "a_ret", fs="l", fp=0.25, ts="r", tp=0.3)
patch(wait_blocks, "a_reap", fs="l", fp=0.2, ts="r", tp=0.3)
patch(wait_blocks, "a_post", fs="r", fp=0.06)
patch(wait_blocks, "sapp", code=["mvp:wait"])
patch(wait_blocks, "papp", code=["mvp:publish"])

WAIT_FOR = {
    "id": "wait_for", "group": GROUP, "title": "Sleep until a sample arrives",
    "lead": "A subscriber blocks in wait_for() on a futex instead of polling; the publisher wakes only subscribers "
            "that are about to sleep.",
    "when": "<p>Samples are rare or irregular, and the consuming thread should not spin a core while it waits: "
            "events, commands, diagnostics.</p>",
    "guarantees": [
        "No lost wake: either the publisher sees <code>sleeping</code> and wakes the subscriber, or the subscriber "
        "sees the sample and does not sleep.",
        "A subscriber without <code>wakeups</code> costs the publisher nothing: its flag is never read and no system "
        "call is made for it.",
        "<code>wait_for()</code> also returns when the channel will never deliver again (publisher gone, revoked), so "
        "a waiting thread can end: at once when the publisher is destroyed, which wakes it, otherwise at its "
        "timeout.",
        "Delivering never blocks the publisher and makes no system call but the futex wake, and that only for a "
        "subscriber that announced it is about to sleep.",
    ],
    "body": """
<p>Polling with <code>take()</code> costs a core. For rare events a subscriber can sleep in
{{API:zd::Subscriber::wait_for|wait_for()}} instead. It asks for that when it subscribes, with
<code>Options::wakeups</code>: the publisher then checks, after delivering to it, whether it announced that it is about
to sleep, and wakes it through a futex on the channel's wake word.</p>
<p>This is the usual futex handshake, split so that each party writes only its own memory: the subscriber writes
<code>sleeping</code> in its block, the publisher writes the wake word in its block. The comment at the top of
<code>wake_protocol.hpp</code> gives the argument for why no wake is lost.</p>""",
    "mvp": "examples/mvp/wait_for.cpp",
    "snippets": {
        "options": {"start": lit("zd::Subscriber<Cfg>::Options options;"),
                    "end": lit("zd::Subscriber<Cfg> sub = domain.subscribe(0, options);"), "title": "asking for wakeups"},
        "wait": {"start": lit("while (events < 5) {"), "block": True, "title": "wait, then take everything"},
        "publish": {"start": lit("for (int i = 1; i <= 5; ++i) {"), "block": True, "title": "rare events"},
    },
    "blocks": wait_blocks,
    "seq": {
        "parts": [part("papp", "publisher app"), part("pub", "Publisher"), part("mem", "shared objects"),
                  part("kern", "futex (kernel)"), part("sub", "Subscriber"), part("sapp", "subscriber app")],
        "steps": [
            step("sapp", "sub", "subscribe(0, wakeups)",
                 "With <code>Options::wakeups</code> the subscriber announces in its block that it may sleep; the "
                 "publisher adds the slot to its wakeups mask when it admits it.",
                 ["mvp:options", "lib:subscription.start"], ["sapp", "sub", "sblock"]),
            step("papp", "pub", "collect() until serving", "The join, as in use case 1.",
                 ["lib:membership.admit"], ["pub", "pblock", "a_reap"]),
            step("sapp", "sub", "wait_for(1s)",
                 "Nothing to take yet: <code>refresh()</code> confirms that the channel still serves, and the "
                 "subscriber prepares to sleep.", ["mvp:wait", "lib:subscriber.wait_for"], ["sapp", "sub"]),
            step("sub", "mem", "seen = wake; sleeping = 1",
                 "It reads the channel's wake word, sets <code>sleeping</code> in its own block, and issues a full "
                 "fence.", ["lib:wake.sleep"], ["sub", "sblock", "a_sleep"]),
            note(["sub"], "still nothing? then wait",
                 "After the fence it checks once more. If the publisher published in between, it sees the sample and "
                 "does not sleep.", ["lib:wake.protocol"], ["sub"]),
            step("sub", "kern", "futex_wait(word, seen)",
                 "Sleeps in the kernel until the wake word changes, or for at most 1 s. A wake that came after "
                 "<code>seen</code> was read has changed the word, so the wait returns at once: no wake is lost.",
                 ["lib:futex.wait"], ["sub", "futex", "a_fwait"]),
            step("papp", "pub", "publish()", "The descriptor is posted as usual.",
                 ["mvp:publish", "lib:publisher.publish"], ["papp", "pub", "pblock", "a_post"]),
            step("pub", "mem", "fence; sleeping?",
                 "<code>wake()</code> looks only at delivered subscribers that allow wakeups: a full fence, then it "
                 "reads <code>sleeping</code> in each one's block. A polling subscriber costs nothing here.",
                 ["lib:publisher.wake", "lib:wake.wake"], ["pub", "sblock", "a_peek"]),
            step("pub", "kern", "bump word; futex_wake_all",
                 "For a sleeping subscriber: increment the wake word and wake its futex.",
                 ["lib:wake.wake", "lib:futex.wake"], ["pub", "futex", "a_fwake"]),
            step("kern", "sub", "returns",
                 "<code>futex_wait</code> returns, <code>sleeping</code> is cleared, and <code>wait_for()</code> "
                 "finds the sample.", ["lib:wake.sleep"], ["futex", "sub", "a_fwait"]),
            step("sapp", "sub", "take() until empty", "It takes everything waiting, then waits again.",
                 ["mvp:wait"], ["sapp", "sub", "a_take", "a_read"]),
        ],
    },
    "api": ["zd::Subscriber::Options", "zd::Subscriber::wait_for", "zd::Subscriber::has_sample",
            "zd::Subscriber::state", "zd::SubscriberState", "zd::Publisher::publish"],
    "tests": ["threads_a_sleeping_subscriber_is_woken_for_every_sample",
              "threads_a_waiting_subscriber_notices_its_publisher_stopping"],
    "pitfalls": [
        "<code>wait_for()</code> returns <code>false</code> on timeout <i>and</i> when the channel has ended: check "
        "<code>state()</code>, as the MVP does.",
        "Without <code>Options::wakeups</code>, <code>wait_for()</code> polls with <code>yield()</code>: correct, but "
        "it does not sleep.",
    ],
}

# ------------------------------------------------------------------ 3. processes

proc_blocks = processes()
patch(proc_blocks, "papp", code=["mvp:publish"])
patch(proc_blocks, "sapp", code=["mvp:loop"])
patch(proc_blocks, "server", code=["mvp:server", "api:zp::TopicServer", "lib:server.serve"])
patch(proc_blocks, "client", code=["mvp:client", "api:zp::TopicClient", "lib:client.connect"])

PROCESSES = {
    "id": "processes", "group": GROUP, "title": "Separate processes",
    "lead": "The publisher process serves its topic over an abstract UNIX socket; subscriber processes map its pool "
            "read-only and read samples in place.",
    "when": "<p>Producer and consumers are separate programs, possibly of different developers or integrity levels, "
            "on one host, and a failure in one must not spread to the others.</p>",
    "guarantees": [
        "Zero copy across processes: the subscriber maps the publisher's pool and reads samples in place.",
        "Through the objects it is given, a subscriber process can write only its own block and its channel's "
        "mailbox: the publisher's block and the pool come as read-only descriptors, and even <code>mprotect</code> "
        "cannot make their mappings writable. This stops faults; a deliberately malicious process could still open "
        "a received object anew, writable, because the objects are not yet write-sealed (see Limits).",
        "Every received object is sealed against shrinking and checked for size before it is mapped, so a mapping "
        "never faults.",
        "No broker and no daemon: the publisher process serves its own socket and never blocks on a client.",
    ],
    "body": """
<p>Between processes the topic's objects are memfds, and the rendezvous is an abstract UNIX socket named after the
topic. The publisher process runs a {{API:zp::TopicServer}}. A subscriber process creates a {{API:zp::TopicClient}},
which connects, sends a descriptor of its own block, and receives descriptors of the publisher's block, the pool and
the channel's mailbox. Only descriptors and two small messages ever cross the socket.</p>
<p>The server needs no thread of its own: it is the publisher's {{API:zd::Rendezvous}}, asked on every
<code>loan()</code> and <code>collect()</code>. It identifies each client process by a pidfd, which later lets it prove
that the process is dead (use case 10).</p>""",
    "mvp": "examples/mvp/processes.cpp",
    "snippets": {
        "config": cfg_snippet(),
        "client": {"start": lit("zp::TopicClient<Cfg> client(topic);"),
                   "end": lit("zd::Subscriber<Cfg> &sub = client.subscriber();"), "title": "the subscriber process connects"},
        "loop": {"start": lit("for (;;) {"), "block": True, "title": "read until the publisher is gone"},
        "fork": {"start": lit("const pid_t child = ::fork();"), "end": lit("::_exit(result);"), "plus": 1,
                 "title": "the subscriber process"},
        "server": {"start": lit("zp::TopicServer<Cfg> server(topic);"), "end": lit("pub.collect();"),
                   "title": "the publisher process serves the topic"},
        "publish": {"start": lit("for (std::uint32_t i = 1; i <= 1000; ++i) {"), "block": True, "title": "publishing"},
    },
    "blocks": proc_blocks,
    "seq": {
        "parts": [part("pub", "publisher process"), part("srv", "TopicServer"), part("kern", "kernel"),
                  part("cli", "TopicClient"), part("sub", "subscriber process")],
        "steps": [
            step("srv", "kern", "memfd_create ×2, seal",
                 "The server creates the publisher's block and the pool as memfds whose size is sealed, maps them "
                 "read-write, and reopens each read-only through <code>/proc/self/fd</code>: those read-only "
                 "descriptors are what subscribers get.",
                 ["mvp:server", "lib:server.ctor", "lib:memfd.create_sealed", "lib:memfd.reopen_read_only"],
                 ["server", "pool", "pblock"]),
            step("srv", "kern", "listen on @zc/demo/…",
                 "It binds an abstract <code>SOCK_SEQPACKET</code> socket named after the topic. A second server for "
                 "the same topic fails here.", ["lib:server.ctor"], ["server", "sock"]),
            step("pub", "srv", "collect() → serve()",
                 "The publisher has the server as its rendezvous and asks it on every <code>loan()</code> and "
                 "<code>collect()</code>. The server answers yes on the first call and then every "
                 "<code>poll_every</code>-th (64 by default), so the socket costs the hot path almost nothing.",
                 ["mvp:server", "lib:server.pending", "lib:server.serve"], ["pub", "a_serve", "server"]),
            step("cli", "kern", "own block; connect",
                 "The client creates its own SubscriberBlock as a sealed memfd, maps it read-write, and connects. It "
                 "retries for up to 2 s, so the subscriber may start first.",
                 ["mvp:client", "lib:client.connect"], ["client", "sblock", "sock"]),
            step("cli", "srv", "Hello + block (read-only)",
                 "<code>Hello</code> carries magic, layout version and fingerprint, type id and the wanted slot; the "
                 "read-only descriptor of the client's block travels with it (<code>SCM_RIGHTS</code>).",
                 ["lib:handshake.messages", "lib:client.connect"], ["client", "sock", "a_hello"]),
            step("srv", "srv", "checks; SO_PEERCRED; pidfd",
                 "<code>welcome()</code> checks the message and the layout fingerprint (a client whose Config gives "
                 "another layout, or whose library has another layout version, is refused), the type id when both "
                 "sides name one, and the peer's credentials against the access rule (by default: the same user). "
                 "Then it takes a pidfd of the peer.",
                 ["lib:server.welcome", "lib:unix.peer_pidfd"], ["server", "a_accept"]),
            step("srv", "pub", "attach(slot, block, mailbox)",
                 "It maps the client's block read-only, creates the channel's mailbox, and attaches both to a free "
                 "slot; <code>attach()</code> checks their tags and returns the epoch.",
                 ["lib:publisher.attach", "lib:membership.open"], ["server", "pub", "sblock", "mailbox"]),
            step("srv", "cli", "Welcome + 3 descriptors",
                 "Slot and epoch, with the publisher's block and the pool (read-only) and the mailbox (read-write).",
                 ["lib:server.welcome"], ["server", "sock", "a_welcome"]),
            step("cli", "sub", "map; construct Subscriber",
                 "The client maps the three objects, refusing any that is not sealed or too small, so a mapping can "
                 "never fault, and constructs the subscriber, which checks every tag and joins with the epoch.",
                 ["lib:client.connect", "lib:memfd.map"], ["client", "sub", "a_fds", "a_open"]),
            step("pub", "sub", "samples flow",
                 "From here on the data path is the one of use case 1: descriptors in the publisher's block, returns "
                 "in the subscriber's block, samples read in place through the read-only mapping.",
                 ["mvp:publish", "mvp:loop"], ["pub", "sub", "a_post", "a_desc", "a_read", "a_ret", "a_reap"]),
            step("pub", "pub", "~Publisher, ~TopicServer",
                 "At the end of the scope, <code>~Publisher</code> marks the header closed and every serving channel "
                 "stopped; then <code>~TopicServer</code> closes the connections. The parent waits for the child.",
                 ["lib:publisher.dtor"], ["pub", "pblock", "server"]),
            step("cli", "sub", "publisher_alive() == false",
                 "The subscriber takes what was delivered before the stop, then finds the connection closed and ends "
                 "its loop.", ["mvp:loop", "lib:client.alive"], ["client", "sub"]),
        ],
    },
    "api": ["zp::TopicServer", "zp::TopicServer::publisher", "zp::TopicClient", "zp::TopicClient::ok",
            "zp::TopicClient::status", "zp::TopicClient::subscriber", "zp::TopicClient::publisher_alive",
            "zp::Handshake", "zp::to_string#Handshake", "zd::Rendezvous"],
    "tests": ["posix_a_subscriber_process_reads_in_place_and_cannot_write_anything_shared",
              "posix_a_received_object_can_be_neither_resized_nor_written",
              "posix_a_subscriber_of_another_layout_type_or_beyond_the_slots_is_refused"],
    "pitfalls": [
        "A topic name is a path such as <code>/demo/process</code> (see the naming rules); there is one server per "
        "name and network namespace.",
        "By default only processes of the server's user may subscribe; see use case 13.",
        "Call <code>collect()</code> now and then even when you publish rarely: joins are served there.",
        "A publisher process that dies without destroying its <code>Publisher</code> leaves the channel serving: "
        "<code>state()</code> does not change. Check <code>publisher_alive()</code> when <code>take()</code> finds "
        "nothing, as the MVP does.",
        "For a typed topic, set the type id on both sides (<code>TopicServer::Options::type_id</code> and the "
        "subscriber's <code>Options::type_id</code>): the handshake compares them only when both are set.",
    ],
}

# ------------------------------------------------------------------ 4. latest

latest_blocks = threads()
add(latest_blocks,
    arrow("a_offer", "pub", "mailbox", "write", "offer · withdraw",
          "The publisher stores the packed <code>{descriptor, sample number}</code> of its newest sample, after "
          "taking back an offer nobody took (exchange with 0).",
          ["lib:channel.offer_latest", "lib:channel.withdraw_offer"]),
    arrow("a_grab", "sub", "mailbox", "write", "exchange(0)",
          "The subscriber takes the offer by exchanging the word with 0: whoever exchanges first owns it.",
          ["lib:subscriber.take_raw"]))
patch(latest_blocks, "mailbox", d="<b>Mailbox</b>: the only word both sides write. It holds the publisher's newest "
      "offer, or 0. The publisher stores an offer only into the empty word and takes an untaken one back with an "
      "exchange; the subscriber takes it with an exchange. Whoever exchanges first owns the offer. A subscriber that "
      "writes anything else into the word cuts off its own channel.")
patch(latest_blocks, "a_post", label="prepare descriptor",
      d="With latest delivery the descriptor is written into the table but not put on the avail ring: the mailbox "
        "names it.")
patch(latest_blocks, "a_desc", label="adopt descriptor",
      d="The subscriber adopts the descriptor the offer names, after the same checks as a queued one.",
      code=["lib:rx.accept"])
patch(latest_blocks, "sapp", code=["mvp:slow"])
patch(latest_blocks, "papp", code=["mvp:publish"])

LATEST = {
    "id": "latest", "group": GROUP, "title": "Always the newest sample",
    "lead": "With latest delivery the publisher offers only its newest sample in a mailbox word and takes back an "
            "offer that was not taken: a slow subscriber never reads a stale sample.",
    "when": "<p>The consumer needs the current state, not the history: a controller reading positions, a display, "
            "a planner that runs slower than its sensors.</p>",
    "guarantees": [
        "While the subscriber holds fewer samples than its grant, <code>take()</code> returns the newest sample "
        "published before it: the MVP counts 0 stale samples.",
        "A slow latest subscriber never makes the publisher wait, and costs it at most one exchange per publish.",
        "Queue and latest subscribers can share one publisher; each subscriber chooses for itself.",
        "Superseded samples are counted, so the subscriber knows how many it skipped.",
    ],
    "body": """
<p>A consumer that needs the newest position, not every position, subscribes with
{{API:zd::Delivery|Delivery::kLatest}}. Instead of queueing descriptors on the ring, the publisher offers its newest
sample in the channel's mailbox, a single 64-bit word, and replaces an offer nobody took. A grant of 2 is enough: one
sample being read and one offered.</p>
<p>The mailbox is the one word both sides write. The publisher stores an offer into the empty word; to take it, the
subscriber exchanges the word with 0, and to replace it, the publisher does the same. Whoever exchanges first owns the
offer: if it was the subscriber, it reads the sample and gives it back through its ring; if it was the publisher,
nobody has seen the sample and it is reclaimed at once.</p>""",
    "mvp": "examples/mvp/latest.cpp",
    "snippets": {
        "config": cfg_snippet(),
        "options": {"start": lit("zd::Subscriber<Cfg>::Options options;"),
                    "end": lit("zd::Subscriber<Cfg> sub = domain.subscribe(0, options);"),
                    "title": "asking for latest delivery"},
        "slow": {"start": lit("while (last != kLast) {"), "block": True, "title": "a slow reader"},
        "publish": {"start": lit("for (std::uint32_t i = 1; i <= kLast; ++i) {"), "block": True,
                    "title": "publishing every 100 µs"},
    },
    "blocks": latest_blocks,
    "seq": {
        "parts": [part("papp", "publisher app"), part("pub", "Publisher"), part("mem", "block · mailbox"),
                  part("sub", "Subscriber"), part("sapp", "subscriber app")],
        "steps": [
            step("sapp", "sub", "subscribe: kLatest",
                 "The subscriber asks for latest delivery in its block; the publisher reads that when it admits the "
                 "slot.", ["mvp:options", "lib:membership.admit"], ["sapp", "sub", "sblock"]),
            step("papp", "pub", "publish(#1)", "<code>deliver()</code> hands over to <code>offer_latest()</code>.",
                 ["mvp:publish", "lib:channel.deliver"], ["papp", "pub", "a_call"]),
            step("pub", "mem", "mailbox = {d1, 1}",
                 "A descriptor is prepared, and the packed <code>{descriptor, sample number}</code> is stored in the "
                 "mailbox with release.", ["lib:channel.offer_latest"], ["pub", "pblock", "mailbox", "a_offer", "a_post"]),
            step("sapp", "sub", "take()",
                 "A plain load first: polling an empty mailbox then does not pull its cache line over.",
                 ["mvp:slow", "lib:subscriber.take_raw"], ["sapp", "sub", "a_take"]),
            step("sub", "mem", "exchange(0) → {d1, 1}",
                 "The subscriber exchanged first, so the offer is its own. It adopts the descriptor after the same "
                 "checks as a queued one.", ["lib:subscriber.take_raw", "lib:rx.accept"],
                 ["sub", "mailbox", "a_grab", "a_desc"]),
            note(["sapp"], "works 2 ms on #1", "Meanwhile the publisher publishes about 20 samples.",
                 ["mvp:slow"], ["sapp", "a_read"]),
            step("papp", "pub", "publish(#2)", "", ["mvp:publish"], ["papp", "pub"]),
            step("pub", "mem", "withdraw: exchange → 0",
                 "The publisher first withdraws its previous offer. It finds 0: the subscriber took #1, which will come "
                 "back through the used ring.", ["lib:channel.withdraw_offer"], ["pub", "mailbox", "a_offer"]),
            step("pub", "mem", "mailbox = {d2, 2}",
                 "The new offer. The grant is now full: #1 is being read, #2 is offered.",
                 ["lib:channel.offer_latest", "lib:channel.room"], ["pub", "mailbox", "a_offer"]),
            step("papp", "pub", "publish(#3)", "", ["mvp:publish"], ["papp", "pub"]),
            step("pub", "mem", "withdraw: exchange → {d2, 2}",
                 "This time the word still holds the offer: nobody took #2. The publisher revokes the descriptor and "
                 "drops its hold on the buffer; #2 is <i>superseded</i>, and counted for the subscriber.",
                 ["lib:channel.withdraw_offer", "lib:tx.revoke"], ["pub", "mailbox", "pblock", "a_offer"]),
            step("pub", "mem", "mailbox = {d3, 3}", "The newest sample is on offer again.",
                 ["lib:channel.offer_latest"], ["pub", "mailbox", "a_offer"]),
            step("sapp", "sub", "~Sample(#1); take()",
                 "Done with #1, which goes back. The next <code>take()</code> gets the newest offer: #3 or later, "
                 "never a stale sample.", ["mvp:slow", "lib:subscriber.release"],
                 ["sapp", "sub", "sblock", "a_ret", "a_grab"]),
        ],
    },
    "api": ["zd::Delivery", "zd::Subscriber::Options", "zd::Subscriber::stats", "zd::SubscriberStats",
            "zd::Subscriber::counters", "zd::ChannelCounters", "zd::ChannelStats"],
    "tests": ["latest_a_slow_subscriber_gets_the_newest_sample",
              "latest_offers_keep_coming_while_the_subscriber_holds_a_sample",
              "latest_respects_the_grant_and_resumes_after_a_release",
              "latest_and_queue_subscribers_share_one_publisher",
              "threads_a_slow_latest_subscriber_always_ends_on_the_newest_sample",
              "direct_a_corrupted_mailbox_cuts_off_only_that_channel"],
    "pitfalls": [
        "Give a latest subscriber a grant of at least 2: with 1, no new offer is made while it holds a sample.",
        "<code>Sample::skipped()</code> counts every sample between two takes, superseded ones included.",
    ],
}

# ------------------------------------------------------------------ 5. addressed

ADDR_D_CH = ("Channel {n} of the publisher's block: its status word and descriptor ring, towards slot {n}.")
addressed_blocks = {
    "w": 940, "h": 380,
    "groups": [
        group("proc", "one process, one thread", 4, 4, 932, 372, "process",
              "One thread plays every part here, so it drives the join handshake itself."),
        group("pbg", "PublisherBlock", 316, 112, 288, 256, "memory",
              "One channel per slot.", ["api:zd::Layout::Channel"]),
    ],
    "blocks": [
        block("papp", "application", 24, 40, 220, 60, "app", "Loans, writes and publishes with a mask.",
              ["mvp:publish"], sub="publish(…, bit(0) | bit(2))"),
        block("pub", "Publisher<Cfg>", 24, 170, 220, 120, "lib",
              "Delivers to <code>serving() &amp; to</code>: the slots that are both addressed and serving.",
              ["lib:publisher.publish"], sub="serving() & to"),
        block("pool", "Pool", 330, 30, 260, 64, "pubmem", "The sample's buffer, shared by both receivers.",
              ["api:zd::Layout::Pool"], sub="one buffer, two holders"),
        block("ch0", "channel[0]", 330, 142, 260, 60, "pubmem", ADDR_D_CH.format(n=0), ["lib:layout.channel"],
              sub="descriptor posted"),
        block("ch1", "channel[1]", 330, 218, 260, 60, "pubmem", ADDR_D_CH.format(n=1) + " Not addressed: untouched.",
              ["lib:layout.channel"], sub="nothing"),
        block("ch2", "channel[2]", 330, 294, 260, 60, "pubmem", ADDR_D_CH.format(n=2), ["lib:layout.channel"],
              sub="descriptor posted"),
        block("subL", "left: slot 0", 700, 142, 216, 60, "lib", "Receives the sample.", ["mvp:take"]),
        block("subM", "middle: slot 1", 700, 218, 216, 60, "lib", "Finds nothing: it was not addressed.",
              ["mvp:take"]),
        block("subR", "right: slot 2", 700, 294, 216, 60, "lib", "Receives the sample.", ["mvp:take"]),
    ],
    "arrows": [
        arrow("a_call", "papp", "pub", "call", "publish()", "The mask is the third argument of <code>publish()</code>.",
              ["mvp:publish"]),
        arrow("a_write", "papp", "pool", "write", "write in place", "The sample is written once.", ["mvp:publish"]),
        arrow("a_p0", "pub", "ch0", "write", "post", "Delivered to slot 0.", ["lib:channel.deliver"]),
        arrow("a_p2", "pub", "ch2", "write", "post", "Delivered to slot 2.", ["lib:channel.deliver"]),
        arrow("a_r0", "ch0", "subL", "read", "take()", "Slot 0 takes the sample and reads the shared buffer in place.",
              ["lib:subscriber.take"]),
        arrow("a_r2", "ch2", "subR", "read", "take()", "Slot 2 takes the sample and reads the same buffer in place.",
              ["lib:subscriber.take"]),
    ],
}

ADDRESSED = {
    "id": "addressed", "group": GROUP, "title": "Publish to some subscribers only",
    "lead": "publish() takes a mask of slots; only addressed subscribers that are serving and have grant left "
            "receive the sample.",
    "when": "<p>A command concerns some consumers only, or one publisher serves several consumers that need "
            "different samples, without a topic for each.</p>",
    "guarantees": [
        "Only the addressed subscribers that are serving and have grant left receive the sample; "
        "<code>receivers</code> says how many did.",
        "The receivers share one buffer, which returns to the pool when the last of them releases it.",
        "Addressing costs nothing extra: the publisher iterates over the set bits of one mask.",
    ],
    "body": """
<p>{{API:zd::Publisher::publish|publish()}} takes a third argument, a {{API:zc::Mask|Mask}} of slots, by default
{{API:zd::Publisher::kEveryone|kEveryone}}. The publisher delivers only to slots that are in the mask and serving;
the others are not touched.</p>
<p>Addressing is routing, not access control. Every subscriber of the topic maps the whole pool read-only, so it could
read a sample addressed to another slot if it knew where to look. Samples that must stay confidential belong to a
topic of their own.</p>""",
    "mvp": "examples/mvp/addressed.cpp",
    "snippets": {
        "setup": {"start": lit("zd::Subscriber<Cfg> left = domain.subscribe(0)"), "end": lit("right = domain.subscribe(2);"),
                  "title": "three subscribers"},
        "join": {"start": lit("while (pub.serving() != 0b111) {"), "block": True, "title": "joining, in one thread"},
        "publish": {"start": lit("auto loan = pub.loan();"),
                    "end": lit("pub.publish(std::move(loan), 18, zc::bit(0) | zc::bit(2));"),
                    "title": "publishing to slots 0 and 2"},
        "take": {"start": lit("const bool l = left.take().has_value();"),
                 "end": lit("const bool r = right.take().has_value();"), "title": "who got it"},
    },
    "blocks": addressed_blocks,
    "seq": {
        "parts": [part("papp", "application"), part("pub", "Publisher"), part("ch", "channels"),
                  part("left", "left (0)"), part("middle", "middle (1)"), part("right", "right (2)")],
        "steps": [
            note(["pub", "ch", "left", "middle", "right"], "three subscribers join",
                 "Each asks for its slot with <code>subscribe(slot)</code>, because the publisher addresses them by "
                 "slot. One thread plays every part, so it drives the join itself: <code>collect()</code> on the "
                 "publisher, <code>refresh()</code> on each subscriber, until all three are serving.",
                 ["mvp:setup", "lib:domain.subscribe", "mvp:join"], ["pub", "subL", "subM", "subR"]),
            step("papp", "pub", "loan(); write", "", ["mvp:publish"], ["papp", "pool", "a_write"]),
            step("papp", "pub", "publish(loan, 18, 0b101)",
                 "The mask names slots 0 and 2. <code>publish()</code> walks <code>serving() &amp; to</code>; slot 1 is "
                 "not even looked at.", ["mvp:publish", "lib:publisher.publish"], ["papp", "pub", "a_call"]),
            step("pub", "ch", "deliver to channel 0", "", ["lib:channel.deliver"], ["pub", "ch0", "a_p0"]),
            step("pub", "ch", "deliver to channel 2", "", ["lib:channel.deliver"], ["pub", "ch2", "a_p2"]),
            step("pub", "pub", "hold(buffer, 0b101)",
                 "The ledger records both channels as holders of the buffer; it is free again when the last of them "
                 "gives it back. Published to nobody, it would be free at once.", ["lib:ledger.hold"], ["pub", "pool"]),
            step("pub", "papp", "{kDelivered, 2}", "The result says how many subscribers got the sample.",
                 ["api:zd::PublishResult"], ["papp", "pub"]),
            step("left", "ch", "take() → the sample", "It reads the shared buffer in place.", ["mvp:take"],
                 ["subL", "ch0", "a_r0", "pool"]),
            step("middle", "ch", "take() → nothing", "Nothing was posted on channel 1.", ["mvp:take"], ["subM", "ch1"]),
            step("right", "ch", "take() → the sample", "The same buffer as slot 0.", ["mvp:take"],
                 ["subR", "ch2", "a_r2", "pool"]),
        ],
    },
    "api": ["zd::Publisher::publish", "zd::PublishResult", "zd::PublishStatus", "zc::Mask", "zc::bit",
            "zd::Publisher::kEveryone", "zd::Subscriber::refresh"],
    "tests": ["direct_routing_to_a_subset_reaches_only_that_subset",
              "ledger_frees_a_buffer_only_when_its_last_holder_lets_go",
              "ledger_published_to_nobody_is_free_at_once"],
    "pitfalls": [
        "Slot numbers are the ones <code>subscribe(slot)</code> asked for, or the ones the rendezvous gave: a "
        "subscriber that asked for any slot learns its slot from <code>sub.slot()</code>, a client that asked for "
        "<code>kAnySlot</code> from <code>client.slot()</code>.",
        "<code>kNoReceivers</code> is not an error: the buffer is already back in the pool.",
    ],
}

USECASES = [THREADS, WAIT_FOR, PROCESSES, LATEST, ADDRESSED]
