"""Use cases 9 to 14: freedom from interference (slow and crashed subscribers, publisher restarts, sealed
publishing, access control) and integration (a rendezvous of your own)."""
from diagrams import arrow, block, group, lit, note, part, patch, step, threads

GROUP = "Freedom from interference"


def cfg_snippet(comments=True):
    return {"start": lit("struct Cfg {"), "block": True, "comments": comments, "title": "the topic's Config"}


# ------------------------------------------------------------------ 9. slow_subscriber

slow_blocks = {
    "w": 940, "h": 400,
    "groups": [
        group("proc", "one process", 4, 4, 932, 392, "process", "Publisher and both subscribers, in one thread."),
        group("poolg", "Pool: kPool = 2 × 2 + 1 = 5 buffers", 300, 30, 340, 112, "memory",
              "Every grant plus the publisher's loan, the isolation minimum: whatever the subscribers hold, the "
              "publisher still finds a free buffer.", ["mvp:config", "lib:traits.isolation"]),
        group("pbg", "PublisherBlock", 300, 166, 340, 214, "memory", "One channel per subscriber.",
              ["api:zd::Layout::Channel"]),
    ],
    "blocks": [
        block("pub", "Publisher", 20, 40, 230, 130, "lib",
              "Publishes 10 samples; <code>loan()</code> never fails. Its statistics count what was dropped for "
              "whom.", ["mvp:loop", "api:zd::Publisher::stats"], sub="loans never fail"),
        block("b0", "b0", 316, 62, 52, 60, "pubmem", "A buffer of the pool.", sub=""),
        block("b1", "b1", 380, 62, 52, 60, "pubmem", "A buffer of the pool.", sub=""),
        block("b2", "b2", 444, 62, 52, 60, "pubmem", "A buffer of the pool.", sub=""),
        block("b3", "b3", 508, 62, 52, 60, "pubmem", "A buffer of the pool.", sub=""),
        block("b4", "b4", 572, 62, 52, 60, "pubmem", "A buffer of the pool.", sub=""),
        block("ch0", "channel[0]: fast", 316, 196, 308, 70, "pubmem",
              "Fast's channel: its grant is never full, every sample arrives.", ["lib:layout.channel"],
              sub="grant 2 · nothing dropped"),
        block("ch1", "channel[1]: stuck", 316, 292, 308, 76, "pubmem",
              "Stuck's channel: full while it holds its 2 samples. The shared <code>dropped</code> counter and the "
              "gap in the next descriptor's tag tell stuck what it lost.", ["lib:layout.channel"],
              sub="dropped 8 · next tag: gap 8"),
        block("fast", "fast: slot 0", 700, 196, 220, 70, "lib", "Takes and releases at once.", ["mvp:loop"],
              sub="10 of 10"),
        block("stuck", "stuck: slot 1", 700, 292, 220, 76, "lib",
              "Takes two samples and keeps them, as a hung subscriber would.", ["mvp:loop", "mvp:recover"],
              sub="holds its whole grant"),
    ],
    "arrows": [
        arrow("a_loan", "pub", "poolg", "write", "loan()", "A free buffer is always there.", ["lib:publisher.loan"]),
        arrow("a_p0", "pub", "ch0", "write", "post", "Delivered.", ["lib:channel.deliver"]),
        arrow("a_p1", "pub", "ch1", "write", "post or drop", "Delivered while stuck has grant left; dropped for it "
              "(and counted) while it holds 2.", ["lib:channel.room"]),
        arrow("a_r0", "ch0", "fast", "read", "take", "", ["lib:subscriber.take"]),
        arrow("a_r1", "ch1", "stuck", "read", "take", "", ["lib:subscriber.take"]),
    ],
}

SLOW_SUBSCRIBER = {
    "id": "slow_subscriber", "group": GROUP, "title": "A slow or hung subscriber",
    "lead": "A subscriber that holds its whole grant loses samples itself, sees exactly what it missed, and costs "
            "nobody else anything.",
    "when": "<p>Always: any subscriber may be slower than its publisher, stall in a debugger, or hang. The question "
            "is who pays for it.</p>",
    "guarantees": [
        "A subscriber that stops taking, or hangs holding samples, loses samples itself and costs nothing to the "
        "publisher or to other subscribers.",
        "<code>loan()</code> never fails because of subscribers: the pool size is checked at compile time.",
        "Loss is visible to the subscriber, both live (shared counters) and exactly per sample "
        "(<code>skipped()</code>).",
        "A subscriber that writes garbage into its used ring or its mailbox is cut off; what it held comes back.",
    ],
    "body": """
<p>This is the core of freedom from interference. Each subscriber may hold at most <code>kGrant</code> samples at once.
While it holds all of them, the publisher drops new samples <i>for that subscriber</i> and counts them; it never waits
for it and never takes back a buffer the subscriber may still be reading. Because the pool covers every grant plus the
publisher's loans ({{API:zd::Traits::kIsolationMinimum|kIsolationMinimum}}), no combination of stuck subscribers can
exhaust it.</p>
<p>The other direction is covered too: the publisher reads a subscriber's ring through checks against its own records.
Returning a buffer the channel does not hold, returning one twice, or an impossible index closes that channel and
takes its buffers back; other channels do not notice (see the tests).</p>""",
    "mvp": "examples/mvp/slow_subscriber.cpp",
    "snippets": {
        "config": cfg_snippet(comments=False),
        "join": {"start": lit("while (pub.serving() != 0b11) {"), "block": True, "title": "joining, in one thread"},
        "loop": {"start": lit("for (std::uint32_t i = 1; i <= 10; ++i) {"), "block": True,
                 "title": "fast takes everything, stuck keeps what it takes"},
        "report": {"start": lit("pub.collect(); // brings the publisher's numbers up to date"),
                   "end": lit("zd::Traits<Cfg>::kPool);"), "title": "the numbers"},
        "recover": {"start": lit("pinned.clear();"), "end": lit("static_cast<unsigned long long>(next->skipped()));"),
                    "title": "stuck recovers and sees its gap"},
    },
    "blocks": slow_blocks,
    "seq": {
        "parts": [part("pub", "Publisher"), part("ch", "channels"), part("fast", "fast"), part("stuck", "stuck")],
        "steps": [
            note(["pub"], "kPool = kSubscribers · kGrant + kWorking",
                 "The pool is at least the isolation minimum: it holds every subscriber's whole grant plus every loan "
                 "the application may hold. When the application asks for a loan it holds fewer than "
                 "<code>kWorking</code>, so a buffer is free whatever the subscribers hold. A smaller pool does not "
                 "compile unless the Config sets <code>kOvercommit</code>.",
                 ["mvp:config", "lib:traits.isolation", "lib:traits.overcommit"], ["pub", "poolg"]),
            step("pub", "ch", "publish #1, #2", "Both subscribers get both.", ["mvp:loop"],
                 ["pub", "ch0", "ch1", "a_p0", "a_p1"]),
            step("stuck", "ch", "take #1, #2; keep them", "Stuck now holds its whole grant, and hangs.",
                 ["mvp:loop"], ["stuck", "ch1", "a_r1", "b0", "b1"]),
            step("fast", "ch", "take, release", "", ["mvp:loop"], ["fast", "ch0", "a_r0"]),
            step("pub", "ch", "publish #3: channel 1 full",
                 "<code>room()</code>: stuck holds 2 of 2. The publisher first takes back any returns, finds none, and "
                 "drops #3 <i>for stuck only</i>: counted in its statistics and in the channel's shared counter.",
                 ["lib:channel.room", "lib:channel.deliver"], ["pub", "ch1", "a_p1"]),
            step("pub", "ch", "#3 to fast", "Fast is not affected.", ["lib:channel.deliver"], ["pub", "ch0", "a_p0"]),
            step("pub", "pub", "loan() still succeeds",
                 "The subscribers hold at most 2 + 2 buffers, and the application holds no other loan when it asks "
                 "for this one: of the five buffers, at least one is free. A loan never fails because of a "
                 "subscriber.", ["lib:publisher.loan"], ["pub", "poolg", "a_loan"]),
            note(["pub", "ch", "fast", "stuck"], "#4 to #10: 8 drops for stuck", "", ["mvp:report"], ["ch1"]),
            step("stuck", "stuck", "counters().dropped = 8",
                 "Stuck can read its loss from the channel's counter even while it is stuck.",
                 ["api:zd::Subscriber::counters"], ["stuck", "ch1"]),
            step("stuck", "ch", "release #1, #2", "It recovers: both buffers go back through its used ring.",
                 ["mvp:recover"], ["stuck", "ch1", "b0", "b1"]),
            step("pub", "ch", "publish #11: tag = gap 8",
                 "The descriptor's tag carries how many samples were not posted since the last one. A gap too long "
                 "for the tag puts the full sample number into the channel's <code>seq</code> array.",
                 ["lib:channel.deliver"], ["pub", "ch1", "a_p1"]),
            step("stuck", "ch", "take: seq 11, skipped 8", "Stuck knows exactly what it missed.",
                 ["mvp:recover", "lib:subscriber.take_raw"], ["stuck", "ch1", "a_r1"]),
        ],
    },
    "api": ["zd::Traits::kIsolationMinimum", "zd::Traits::kIsolated", "zd::Subscriber::counters",
            "zd::ChannelCounters", "zd::Publisher::stats", "zd::ChannelStats", "zd::Publisher::free_buffers",
            "zd::Subscriber::Sample::seq", "zd::Subscriber::Sample::skipped"],
    "tests": ["direct_a_subscriber_holding_its_grant_costs_nobody_else", "direct_loss_is_visible_to_the_subscriber_itself",
              "direct_a_gap_too_long_for_the_descriptor_tag_is_still_exact",
              "direct_a_forged_return_cuts_off_only_the_offender_and_frees_what_it_held",
              "direct_a_corrupted_mailbox_cuts_off_only_that_channel",
              "ring_publisher_side_refuses_impossible_returns"],
    "pitfalls": [
        "Choose <code>kGrant</code> for the longest a subscriber legitimately holds samples; each unit of grant costs "
        "<code>kSubscribers</code> buffers of pool memory.",
        "<code>held()</code>, <code>stats()</code> and <code>free_buffers()</code> are brought up to date by "
        "<code>collect()</code>.",
    ],
}

# ------------------------------------------------------------------ 10. crash_recovery

crash_blocks = {
    "w": 940, "h": 420,
    "groups": [
        group("pp", "publisher process", 4, 4, 300, 412, "process", "Runs the publisher and its TopicServer."),
        group("mem", "shared memory", 330, 4, 280, 412, "memory", "The topic's objects."),
        group("sp1", "crashed subscriber process", 636, 4, 300, 196, "process", "Killed while holding samples."),
        group("sp2", "successor process", 636, 216, 300, 200, "process", "Takes over the slot.", lb=True),
    ],
    "blocks": [
        block("pub", "Publisher", 20, 40, 268, 110, "lib",
              "Keeps publishing; the dead subscriber's slot only drops samples, until the proof arrives.",
              ["mvp:watch"], sub="slot 0: epoch 1, then 2"),
        block("server", "TopicServer", 20, 190, 268, 130, "lib",
              "Holds a pidfd of every client process, taken from the socket when it connected.",
              ["lib:server.watch", "lib:server.welcome"], sub="a pidfd per client"),
        block("pool", "Pool", 346, 40, 248, 70, "pubmem", "Two buffers pinned by the crasher.",
              ["api:zd::Layout::Pool"], sub="2 buffers pinned"),
        block("pblock", "PublisherBlock", 346, 130, 248, 70, "pubmem",
              "Channel 0's status word: closed when reset, then open and serving with epoch 2.",
              ["lib:layout.channel"], sub="channel[0] status"),
        block("sblock", "SubscriberBlock (crasher)", 346, 220, 248, 70, "submem",
              "Nobody writes it any more; the server unmaps it when it hangs up.",
              ["api:zd::Layout::SubscriberBlock"], sub="no more returns"),
        block("pidfd", "pidfd of the crasher", 346, 320, 248, 70, "kernel",
              "Refers to that process and no other, even after its pid is reused; readable once it has exited.",
              ["lib:unix.peer_pidfd", "lib:pod.from_pidfd"], sub="readable once it exited"),
        block("crasher", "Subscriber (killed)", 652, 40, 268, 120, "lib",
              "Took its whole grant, then was killed with SIGKILL: no destructor ran, nothing was given back.",
              ["mvp:crash"], sub="held its whole grant"),
        block("successor", "Subscriber", 652, 252, 268, 120, "lib", "Connects after the reset and gets slot 0.",
              ["mvp:successor"], sub="slot 0, epoch 2"),
    ],
    "arrows": [
        arrow("a_pin", "pool", "crasher", "read", "pinned", "The crasher's two samples were never released.",
              ["mvp:crash"]),
        arrow("a_poll", "server", "pidfd", "signal", "poll()", "<code>watch()</code> polls each pidfd, without "
              "blocking, from <code>serve()</code>.", ["lib:server.watch"]),
        arrow("a_reset", "server", "pub", "call", "reset(proof)", "With a proof for slot 0, epoch 1.",
              ["lib:publisher.reset"]),
        arrow("a_back", "pub", "pool", "write", "buffers back", "Everything the channel held returns to the ledger.",
              ["lib:channel.release", "lib:ledger.drop_channel"]),
        arrow("a_status", "pub", "pblock", "write", "closed, then epoch 2",
              "The slot is closed, and opened again for the successor.", ["lib:membership.close"]),
        arrow("a_join", "pblock", "successor", "read", "serving", "The successor joins slot 0.",
              ["lib:subscription.refresh"]),
    ],
}

CRASH_RECOVERY = {
    "id": "crash_recovery", "group": GROUP, "title": "A subscriber process crashes",
    "lead": "The publisher takes back a crashed subscriber's buffers once it holds a proof that the process is gone, "
            "never on suspicion.",
    "when": "<p>A subscriber process dies holding samples: a crash, a kill, an out-of-memory kill. Its slot and "
            "buffers must come back without the application doing anything.</p>",
    "guarantees": [
        "A crashed subscriber's buffers and slot come back by themselves: the server proves the death with a pidfd.",
        "Buffers are never taken from a subscriber that is merely slow: a slot whose subscriber neither left nor "
        "broke the protocol is reset only with a proof of death.",
        "A proof names the slot's epoch; a proof for an earlier incarnation is ignored, so it cannot harm the "
        "successor.",
        "A stale incarnation that still writes into its old block cannot disturb the new one, which has fresh "
        "objects and a new epoch.",
    ],
    "body": """
<p>A subscriber process can die at any moment, holding samples. The publisher must get the buffers back eventually, but
must never take them from a subscriber that is only slow: that would change data under a reader. The difference is a
proof, a {{API:zd::ProofOfDeath}} for the slot's current incarnation.</p>
<p>Between processes the {{API:zp::TopicServer}} makes the proof itself, from a pidfd of the client process. A pidfd
refers to one process and turns readable when that process exits. When <code>SO_PEERPIDFD</code> works (Linux 6.5,
with C library headers that define it) the server takes the pidfd from the connection itself, so it is certainly the
connected process; otherwise it opens one by the peer's pid, and if the client dies before that, its pid may already
belong to another process. That can only delay a reset, never cause a wrong one: the client is dead already.
In one process, the {{API:zd::LocalDomain}} vouches for a subscriber whose object was destroyed
({{API:zd::ProofOfDeath::unverified|unverified()}}); a rendezvous of your own can use either.</p>""",
    "mvp": "examples/mvp/crash_recovery.cpp",
    "snippets": {
        "crash": {"start": lit("[[noreturn]] void crash_while_holding(const std::string &topic) {"), "block": True,
                  "title": "a subscriber that dies holding its grant"},
        "watch": {"start": lit("while (::waitpid(crasher, &status, WNOHANG) != crasher) {"), "block": True,
                  "title": "the publisher keeps publishing"},
        "reset": {"start": lit("while (!pub.slot_free(0))"), "end": lit("zd::Traits<Cfg>::kPool);"),
                  "title": "the slot is reset"},
        "successor": {"start": lit("const pid_t successor = ::fork();"), "end": lit("pub.stats(0).incarnations);"),
                      "title": "a successor takes the slot"},
    },
    "blocks": crash_blocks,
    "seq": {
        "parts": [part("pub", "Publisher"), part("srv", "TopicServer"), part("kern", "kernel"),
                  part("crash", "crasher"), part("succ", "successor")],
        "steps": [
            step("crash", "srv", "connect, Hello",
                 "As in use case 3. The server takes a pidfd of the client process: from the socket itself "
                 "(<code>SO_PEERPIDFD</code>), or with <code>pidfd_open</code> of the peer's pid where that is not "
                 "available.",
                 ["lib:server.welcome", "lib:unix.peer_pidfd"], ["crasher", "server", "pidfd"]),
            step("crash", "crash", "take 2 samples; SIGKILL",
                 "The crasher takes its whole grant and is killed: it never gives the buffers back and never leaves.",
                 ["mvp:crash"], ["crasher", "pool", "a_pin"]),
            step("pub", "pub", "publish: dropped for slot 0",
                 "The publisher keeps publishing. The slot holds its grant, so samples are dropped for it; nothing "
                 "else changes.", ["mvp:watch", "lib:channel.room"], ["pub"]),
            note(["pub"], "slow or dead?",
                 "A full channel looks the same whether its subscriber is slow or dead. Taking buffers back from a slow "
                 "one would change data under its reader, so the publisher waits for a proof.", ["lib:pod.from_pidfd"],
                 ["pub"]),
            step("srv", "kern", "poll(pidfd)",
                 "In <code>serve()</code>, <code>watch()</code> polls every client's pidfd without blocking.",
                 ["lib:server.watch"], ["server", "pidfd", "a_poll"]),
            step("kern", "srv", "readable: it exited", "", ["lib:pod.from_pidfd"], ["pidfd", "server"]),
            step("srv", "pub", "reset(proof: slot 0, epoch 1)",
                 "<code>ProofOfDeath::from_pidfd()</code> makes a proof only from a readable pidfd. "
                 "<code>reset()</code> accepts it only for the slot's current epoch, so a late proof cannot end a "
                 "successor.", ["lib:pod.from_pidfd", "lib:publisher.reset"], ["server", "pub", "a_reset"]),
            step("pub", "pub", "close: buffers back",
                 "The channel lets go of its ring and mailbox, and every buffer it held is dropped from the ledger: "
                 "all three are free again.", ["lib:publisher.close", "lib:channel.release", "lib:ledger.drop_channel"],
                 ["pub", "pool", "a_back", "a_status"]),
            step("succ", "srv", "connect", "A successor gets slot 0 with epoch 2.", ["mvp:successor"],
                 ["successor", "server"]),
            step("pub", "succ", "samples flow", "", ["mvp:successor"], ["pub", "successor", "a_join"]),
        ],
    },
    "api": ["zd::ProofOfDeath", "zd::ProofOfDeath::from_pidfd", "zd::ProofOfDeath::unverified", "zd::Publisher::reset",
            "zd::Publisher::slot_free", "zd::Publisher::held", "zd::ChannelStats", "zp::TopicServer"],
    "tests": ["posix_a_killed_subscriber_process_is_reset_by_a_verified_proof",
              "direct_reset_needs_a_proof_for_the_current_incarnation",
              "direct_a_stale_incarnation_cannot_disturb_its_successor",
              "direct_a_destroyed_subscriber_frees_its_slot_even_before_joining",
              "direct_leave_returns_everything_and_frees_the_slot"],
    "pitfalls": [
        "A hung but living subscriber keeps its grant until it is killed: that is the price of never taking buffers "
        "from a reader. Its loss stays in its own channel (use case 9).",
        "The server checks pidfds from <code>collect()</code> and <code>loan()</code>: a publisher that calls neither "
        "never recovers a slot.",
    ],
}

# ------------------------------------------------------------------ 11. publisher_restart

restart_blocks = threads()
patch(restart_blocks, "pub", label="Publisher<Cfg>", sub="incarnation 1, then 2",
      d="Two publishers, one after the other, on the same block. Each bumps the header's incarnation and continues "
        "the slots' epochs.", code=["lib:publisher.ctor", "lib:membership.restart"])
patch(restart_blocks, "pblock", sub="state · incarnation · status",
      d="The header's <code>state</code> and <code>incarnation</code>, and each channel's status word, tell a "
        "subscriber whether its publisher is still the one it joined.", code=["api:zd::Layout::Header"])
patch(restart_blocks, "sub", sub="kServing → kPublisherGone",
      d="A subscription belongs to one publisher incarnation. It takes what was delivered, then ends.",
      code=["mvp:first", "lib:subscription.refresh"])
patch(restart_blocks, "mailbox", d="Unused here: queue delivery.")

PUBLISHER_RESTART = {
    "id": "publisher_restart", "group": GROUP, "title": "The publisher stops or restarts",
    "lead": "Subscribers take what was delivered before the stop, then see kPublisherGone; a restarted publisher is a "
            "new incarnation that they subscribe to again.",
    "when": "<p>The publishing application stops its publisher and starts a new one, for an update or a "
            "reconfiguration, or its process is restarted by a supervisor, while subscribers keep running.</p>",
    "guarantees": [
        "When a publisher is destroyed, each subscriber first takes everything delivered to it; then it sees "
        "<code>kPublisherGone</code>.",
        "A restarted publisher is a new incarnation: it never serves a subscription of the old one by mistake.",
        "A subscriber asleep in <code>wait_for()</code> is woken when the publisher is destroyed.",
    ],
    "body": """
<p>A publisher can stop and start again. Its subscribers must neither lose what was already delivered nor take a new
publisher for the old one.</p>
<p>The header's <i>incarnation</i> counts publishers on the topic's block. A subscription belongs to one incarnation:
when that publisher is destroyed, the subscriber first takes what it was given, then reports
{{API:zd::SubscriberState|kPublisherGone}}. To follow the topic across restarts the application subscribes again;
between processes it connects again once {{API:zp::TopicClient::publisher_alive|publisher_alive()}} turns
false.</p>
<p>All of this needs the publisher's destructor. A publisher process that dies without running it leaves its
channels <i>serving</i>: a subscriber's <code>state()</code> does not change, and one asleep in
<code>wait_for()</code> wakes only at its timeout. Between processes the kernel closes the connection, so
<code>publisher_alive()</code> turns false: check it whenever <code>take()</code> finds nothing.</p>""",
    "mvp": "examples/mvp/publisher_restart.cpp",
    "snippets": {
        "join": {"start": lit("void join(zd::Publisher<Cfg> &pub, zd::Subscriber<Cfg> &sub) {"), "block": True,
                 "title": "joining, in one thread"},
        "first": {"start": lit("zd::Subscriber<Cfg> sub = domain.subscribe(0);"),
                  "end": lit("drained = taken == 3 && sub.state() == zd::SubscriberState::kPublisherGone;"),
                  "title": "the first publisher stops"},
        "restart": {"start": lit("zd::Publisher<Cfg> pub = domain.publisher(); // restarted: incarnation 2"),
                    "end": lit("publish(pub, 4);"), "title": "restarted, subscribed again"},
    },
    "blocks": restart_blocks,
    "seq": {
        "parts": [part("pub1", "Publisher #1"), part("mem", "PublisherBlock"), part("sub1", "Subscriber (1st)"),
                  part("pub2", "Publisher #2"), part("sub2", "Subscriber (2nd)")],
        "steps": [
            step("pub1", "mem", "incarnation = 1; ready",
                 "Every publisher constructed on the block bumps the header's incarnation and continues the slots' "
                 "epochs from what the previous one left.", ["lib:publisher.ctor", "lib:membership.restart"],
                 ["pub", "pblock"]),
            step("sub1", "mem", "join; remembers incarnation 1",
                 "When it meets the publisher, the subscriber remembers its incarnation.",
                 ["mvp:first", "lib:subscription.meet"], ["sub", "pblock", "a_desc"]),
            step("pub1", "mem", "publish #1, #2, #3", "", ["mvp:first"], ["pub", "pblock", "a_post"]),
            step("pub1", "mem", "~Publisher: closed; channel 0 stopped",
                 "The header first, then every channel word: serving channels become <i>stopped</i>, the others "
                 "closed, and sleeping subscribers are woken. Nothing is taken back: what was delivered stays with the "
                 "subscriber.", ["lib:publisher.dtor", "lib:membership.stop_all"], ["pub", "pblock"]),
            step("sub1", "mem", "take #1, #2, #3",
                 "<code>refresh()</code> sees <i>stopped</i> for the same incarnation while something still waits, "
                 "so it keeps serving.", ["lib:subscription.refresh"], ["sub", "pblock", "a_desc", "a_read"]),
            step("sub1", "sub1", "kPublisherGone",
                 "Nothing is left: the state becomes final, and the application drops this subscription.",
                 ["mvp:first"], ["sub"]),
            step("pub2", "mem", "incarnation = 2", "Epochs go on from where publisher #1 left them.",
                 ["mvp:restart", "lib:membership.restart"], ["pub", "pblock"]),
            step("sub2", "mem", "subscribe again: new epoch",
                 "A new subscription is a new incarnation with a new epoch; an old subscriber can never be mistaken "
                 "for it.", ["mvp:restart"], ["sub", "sblock"]),
            step("pub2", "sub2", "sample 1 of incarnation 2",
                 "Sample numbers start at 1 again for each incarnation of a channel.", ["mvp:restart"],
                 ["pub", "sub", "a_post", "a_desc"]),
        ],
    },
    "api": ["zd::SubscriberState", "zd::Subscriber::state", "zd::to_string#SubscriberState",
            "zd::Publisher::incarnation", "zd::Publisher::~Publisher", "zp::TopicClient::publisher_alive"],
    "tests": ["direct_a_publisher_restart_is_noticed_by_its_subscribers",
              "direct_samples_published_before_the_publisher_stops_are_still_taken",
              "membership_epochs_go_on_after_a_close_and_across_publishers",
              "membership_stop_all_stops_serving_slots_and_closes_the_rest",
              "threads_a_waiting_subscriber_notices_its_publisher_stopping"],
    "pitfalls": [
        "In one process, a new publisher reuses the domain's pool and starts with every buffer free. Destroy the old "
        "subscriptions first, as the MVP does: samples they still hold could otherwise be overwritten, and samples "
        "still queued for them are lost.",
        "Between processes, a restarted publisher process creates new memfds, so subscribers must connect again.",
        "Sample numbers start at 1 for each incarnation of a channel.",
    ],
}

# ------------------------------------------------------------------ 12. sealed_publishing

sealed_blocks = {
    "w": 940, "h": 320,
    "groups": [
        group("pp", "publisher process", 4, 4, 600, 312, "process", "The publisher's application and its mapping."),
        group("sp", "subscriber", 630, 4, 306, 312, "thread", "Reads what was published."),
    ],
    "blocks": [
        block("papp", "application", 20, 40, 240, 70, "app",
              "Keeps a pointer into a loaned buffer, which it should not.", ["mvp:loan"], sub="keeps a stale pointer"),
        block("pub", "Publisher", 20, 170, 240, 110, "lib",
              "With <code>kSealPublished</code>, <code>loan()</code> unseals a buffer and <code>publish()</code> seals "
              "it.", ["mvp:config", "lib:publisher.publish"], sub="kSealPublished = true"),
        block("mapping", "the buffer, as the publisher maps it", 322, 30, 266, 100, "pubmem",
              "Writable while loaned; read-only from <code>publish()</code> until it is lent out again.",
              ["lib:publisher.loan"], sub="writable while loaned · then read-only"),
        block("mmu", "MMU: mprotect", 322, 200, 266, 80, "kernel",
              "Two <code>mprotect</code> calls per sample switch the page between writable and read-only.",
              ["lib:pages.protect"], sub="a late write faults"),
        block("sub", "Subscriber", 650, 40, 270, 110, "lib", "Reads the value that was published.", ["mvp:check"],
              sub="reads 1, not 2"),
    ],
    "arrows": [
        arrow("a_w", "papp", "mapping", "write", "writes", "While the buffer is loaned: allowed.", ["mvp:loan"],
              fs="r", fp=0.3, ts="l", tp=0.3),
        arrow("a_late", "papp", "mmu", "signal", "late write", "After <code>publish()</code>: the write faults "
              "(SIGSEGV) instead of changing the sample.", ["mvp:late"], fs="r", fp=0.85, ts="l", tp=0.25),
        arrow("a_prot", "pub", "mmu", "call", "mprotect", "Read-write in <code>loan()</code>, read-only in "
              "<code>publish()</code>.", ["lib:pages.protect"], fs="r", fp=0.7, ts="l", tp=0.75),
        arrow("a_seal", "mmu", "mapping", "signal", "page protection", "", ["lib:pages.protect"]),
        arrow("a_r", "mapping", "sub", "read", "reads", "The subscriber reads the buffer in place.", ["mvp:check"]),
    ],
}

SEALED_PUBLISHING = {
    "id": "sealed_publishing", "group": GROUP, "title": "Seal what was published",
    "lead": "With kSealPublished a published buffer is read-only for the publisher too, until it is lent out again: "
            "a stale pointer faults instead of changing a sample.",
    "when": "<p>The publishing application is large or of lower integrity than its readers, and a bug that writes "
            "through a kept pointer must not change data that subscribers are reading.</p>",
    "guarantees": [
        "Once published, a sample cannot be changed through the publisher's own mapping: a late write faults. This "
        "rests on <code>mprotect</code> succeeding, which <code>loan()</code> and <code>publish()</code> do not "
        "check yet (see Limits).",
        "Subscriber mappings are read-only between processes; with sealing, the publisher's own mapping of a "
        "published buffer is read-only too.",
    ],
    "body": """
<p>Freedom from interference also concerns the publisher's own application. A bug that keeps a pointer into a
published buffer could change a sample while subscribers read it. With <code>kSealPublished = true</code> in the
Config, the publisher's mapping of each buffer is writable only while the buffer is loaned:
{{API:zd::Publisher::publish|publish()}} makes it read-only with <code>mprotect</code> before handing it over, and
{{API:zd::Publisher::loan|loan()}} makes it writable again when it is lent anew.</p>
<p>Buffers are then page-aligned ({{API:zd::Traits::kBufferAlign|kBufferAlign}}) and their size must be a multiple
of the page size. Each sample costs two <code>mprotect</code> calls and the TLB invalidation that comes with them, so
sealing is meant for large samples such as images, where that is small next to the sample's own cost.</p>""",
    "mvp": "examples/mvp/sealed_publishing.cpp",
    "snippets": {
        "config": cfg_snippet(),
        "loan": {"start": lit("auto loan = pub.loan();"), "end": lit("(void)pub.publish(std::move(loan), Cfg::kBufferSize);"),
                 "title": "a pointer kept past publish()"},
        "late": {"start": lit("const pid_t child = ::fork();"), "end": lit("::_exit(0);"), "plus": 1,
                 "title": "the late write, in a child process"},
        "check": {"start": lit("auto sample = sub.take();"), "end": lit("sample ? sample->data()[0] : 0u);"),
                  "title": "what the subscriber reads"},
    },
    "blocks": sealed_blocks,
    "seq": {
        "parts": [part("app", "application"), part("pub", "Publisher"), part("mmu", "kernel (mprotect)"),
                  part("sub", "Subscriber")],
        "steps": [
            step("app", "pub", "loan()", "The buffer is made writable before it is lent.",
                 ["mvp:loan", "lib:publisher.loan"], ["papp", "pub"]),
            step("pub", "mmu", "mprotect(buffer, read-write)", "", ["lib:pages.protect"], ["pub", "mmu", "a_prot"]),
            step("app", "app", "stale = data(); stale[0] = 1",
                 "The application keeps a pointer into the buffer, which it should not.", ["mvp:loan"],
                 ["papp", "mapping", "a_w"]),
            step("app", "pub", "publish()", "", ["mvp:loan"], ["papp", "pub"]),
            step("pub", "mmu", "mprotect(buffer, read-only)",
                 "Before the descriptor is posted, the buffer becomes read-only for the publisher's process too, and "
                 "stays so until it is lent out again.", ["lib:publisher.publish", "lib:pages.protect"],
                 ["pub", "mmu", "mapping", "a_prot", "a_seal"]),
            step("app", "mmu", "*stale = 2 → SIGSEGV",
                 "The late write faults instead of changing what subscribers read. The MVP makes it in a forked "
                 "child, whose fault handler exits with 77.", ["mvp:late"], ["papp", "mmu", "a_late"]),
            step("sub", "sub", "take(): reads 1", "The subscriber reads what was published, not the late write.",
                 ["mvp:check"], ["sub", "a_r"]),
        ],
    },
    "api": ["zd::Traits::kSealPublished", "zd::Traits::kBufferAlign", "zd::kPageSize", "zd::Publisher::loan",
            "zd::Publisher::publish"],
    "tests": ["posix_sealed_publishing_makes_a_published_buffer_read_only_for_the_publisher"],
    "pitfalls": [
        "<code>kBufferSize</code> must be a multiple of the page size, or the Config does not compile.",
        "In one process (<code>LocalDomain</code>) subscriber threads read through the same mapping; reading stays "
        "allowed.",
    ],
}

# ------------------------------------------------------------------ 13. access_control

access_blocks = {
    "w": 940, "h": 380,
    "groups": [
        group("pp", "publisher process", 4, 4, 300, 372, "process", "Serves the topic with an access rule."),
        group("gt", "trusted process", 620, 4, 316, 180, "process", "The process the rule admits."),
        group("gs", "another process", 620, 196, 316, 180, "process", "A process the rule refuses."),
    ],
    "blocks": [
        block("pub", "Publisher", 20, 40, 268, 100, "lib", "Gets the admitted subscriber in slot 1.",
              ["lib:publisher.attach"], sub="slot 1 attached"),
        block("server", "TopicServer", 20, 180, 268, 170, "lib",
              "<code>Options::allow</code> decides from the peer's credentials; <code>pick_slot()</code> honours a "
              "requested slot if it is free.", ["mvp:server", "lib:server.welcome", "lib:server.pick_slot"],
              sub="allow(peer) · pick_slot()"),
        block("sock", "abstract UNIX socket", 340, 200, 240, 80, "kernel",
              "The kernel attaches the peer's credentials to the connection (<code>SO_PEERCRED</code>): pid, uid and "
              "gid, which the client cannot forge.", ["lib:server.welcome"], sub="SO_PEERCRED: pid · uid · gid"),
        block("trusted", "TopicClient: slot 1", 636, 40, 284, 110, "lib", "Asks for slot 1 and gets it.",
              ["mvp:subscribe"], sub="→ kOk, slot 1"),
        block("stranger", "TopicClient: any slot", 636, 232, 284, 110, "lib",
              "Asks for any slot and is refused; it receives no objects.", ["mvp:subscribe"], sub="→ kDenied"),
    ],
    "arrows": [
        arrow("a_t", "trusted", "sock", "signal", "Hello ⇄ Welcome", "Handshake of the trusted process.",
              ["lib:handshake.messages"], both=True),
        arrow("a_s", "stranger", "sock", "signal", "Hello ⇄ refusal", "Handshake of the other process.",
              ["lib:handshake.messages"], both=True),
        arrow("a_cred", "sock", "server", "signal", "credentials", "Read with <code>getsockopt</code>.",
              ["lib:server.welcome"], both=True),
        arrow("a_attach", "server", "pub", "call", "attach(slot 1)", "Only for the admitted client.",
              ["lib:publisher.attach"]),
    ],
}

ACCESS_CONTROL = {
    "id": "access_control", "group": GROUP, "title": "Who may subscribe, and where",
    "lead": "A TopicServer admits processes by their kernel credentials; a client may ask for a particular slot or "
            "for any free one.",
    "when": "<p>Not every process on the host may read a topic, or a consumer must sit in a known slot because the "
            "publisher addresses it.</p>",
    "guarantees": [
        "Only processes the rule admits get the topic's objects; others receive nothing but a refusal.",
        "Credentials come from the kernel (<code>SO_PEERCRED</code>), not from the message.",
        "A client whose Config gives another layout, or whose library has another layout version, is refused in "
        "the handshake; so is one of another sample type, when both sides name a type id.",
    ],
    "body": """
<p>A {{API:zp::TopicServer}} decides who may subscribe. By default it admits processes running as its own effective
user; {{API:zp::TopicServer::Options|Options::allow}} replaces that rule by any function of the peer's pid, uid and
gid. A {{API:zp::TopicClient}} may ask for a particular slot (useful when slots mean something to the publisher, as
with addressed publishing) or for any free one, {{API:zp::kAnySlot}}.</p>
<p>Every refusal arrives as a {{API:zp::Handshake}} value: denied by the rule, no free slot, layout mismatch, type
mismatch, timeout, and so on.</p>""",
    "mvp": "examples/mvp/access_control.cpp",
    "snippets": {
        "subscribe": {"start": lit("zp::Handshake subscribe(const std::string &topic, std::uint32_t slot) {"),
                      "block": True, "title": "a client asking for a slot"},
        "rule": {"start": lit("// The server's rule: only the process whose pid"),
                 "end": lit("return peer.pid == *static_cast<const pid_t *>(context);"), "plus": 1,
                 "title": "the access rule"},
        "forks": {"start": lit("const pid_t trusted = ::fork(); // asks for slot 1"),
                  "end": lit("::_exit(subscribe(topic, zp::kAnySlot) == zp::Handshake::kDenied ? 0 : 1);"),
                  "title": "two client processes"},
        "server": {"start": lit("pid_t allowed = trusted;"), "end": lit("zd::Publisher<Cfg> pub = server.publisher();"),
                   "title": "the server with its rule"},
    },
    "blocks": access_blocks,
    "seq": {
        "parts": [part("trusted", "trusted process"), part("stranger", "another process"), part("srv", "TopicServer"),
                  part("pub", "Publisher")],
        "steps": [
            step("srv", "srv", "Options::allow = only_the_trusted",
                 "The rule is a plain function of the peer's credentials, with a context pointer. Without one, the "
                 "server admits processes of its own effective user.", ["mvp:rule", "mvp:server"], ["server"]),
            step("trusted", "srv", "Hello(slot 1) + block", "", ["mvp:subscribe", "lib:handshake.messages"],
                 ["trusted", "sock", "a_t"]),
            step("srv", "srv", "SO_PEERCRED → allow(peer): yes",
                 "The credentials come from the kernel, not from the message: a client cannot claim another pid or "
                 "uid.", ["lib:server.welcome"], ["server", "sock", "a_cred"]),
            step("srv", "pub", "pick_slot(1); attach",
                 "A requested slot must be free; with <code>kAnySlot</code> the server takes the lowest free one.",
                 ["lib:server.pick_slot", "lib:publisher.attach"], ["server", "pub", "a_attach"]),
            step("srv", "trusted", "Welcome(kOk, slot 1)", "", ["lib:server.welcome"], ["trusted", "sock", "a_t"]),
            step("stranger", "srv", "Hello(kAnySlot) + block", "", ["mvp:subscribe"], ["stranger", "sock", "a_s"]),
            step("srv", "srv", "allow(peer): no", "", ["mvp:rule"], ["server", "a_cred"]),
            step("srv", "stranger", "Welcome(kDenied)",
                 "The refusal comes back as a <code>Handshake</code> value, <code>client.status()</code>, readable with "
                 "<code>to_string()</code>. No objects are sent.", ["lib:handshake.messages"],
                 ["stranger", "sock", "a_s"]),
        ],
    },
    "api": ["zp::TopicServer::Options", "zp::TopicClient::Options", "zp::kAnySlot", "zp::Handshake",
            "zp::TopicClient::status", "zp::TopicClient::slot", "zp::to_string#Handshake"],
    "tests": ["posix_a_subscriber_of_another_layout_type_or_beyond_the_slots_is_refused",
              "direct_a_second_subscriber_for_a_taken_slot_is_refused"],
    "pitfalls": [
        "The topic's socket name is not protected: any local process can bind it first and pose as the publisher, or "
        "flood it with connections. See Limits.",
        "Admitting a process lets it read every sample of the topic; there is no confidentiality between "
        "subscribers.",
    ],
}

# ------------------------------------------------------------------ 14. custom_rendezvous

custom_blocks = {
    "w": 940, "h": 440,
    "groups": [
        group("tp", "publisher side", 4, 4, 300, 432, "thread", "The publisher and the rendezvous it calls."),
        group("mem", "your memory (heap, hypervisor, …)", 330, 4, 280, 432, "memory",
              "Anything that gives each party a mapping of zeroed, aligned memory: the heap here, a hypervisor "
              "region or a static carve-out elsewhere.", ["mvp:region"]),
        group("ts", "subscriber side", 636, 4, 300, 432, "thread", "The subscriber, wired by hand."),
    ],
    "blocks": [
        block("pub", "Publisher", 20, 40, 268, 110, "lib",
              "Wired to the publisher's two objects, with the rendezvous in its options.",
              ["mvp:publisher", "lib:publisher.ctor"], sub="Wiring{block, pool} · Options::rendezvous"),
        block("handover", "Handover : Rendezvous", 20, 200, 268, 150, "lib",
              "Your rendezvous: <code>pending()</code> is asked on every <code>collect()</code>; <code>serve()</code> "
              "attaches the waiting subscriber and publishes the epoch.", ["mvp:handover", "lib:rendezvous.iface"],
              sub="pending() · serve(pub) → attach()"),
        block("pblock", "PublisherBlock", 346, 40, 248, 70, "pubmem", "Constructed with <code>Layout::construct()"
              "</code>.", ["mvp:objects"], sub="construct() stamps the tag"),
        block("pool", "Pool", 346, 130, 248, 70, "pubmem", "Constructed likewise.", ["mvp:objects"]),
        block("sblock", "SubscriberBlock", 346, 230, 248, 70, "submem", "One per subscriber incarnation.",
              ["mvp:objects"]),
        block("mailbox", "Mailbox", 346, 320, 248, 70, "mail", "One per subscriber incarnation.", ["mvp:objects"]),
        block("sub", "Subscriber", 652, 40, 268, 320, "lib",
              "Wired to all four objects; its epoch arrives through <code>epoch_source</code>.",
              ["mvp:subscriber", "lib:subscriber.ctor"], sub="Wiring: 4 objects · slot · epoch_source"),
    ],
    "arrows": [
        arrow("a_poll", "pub", "handover", "call", "pending()? serve()", "From <code>collect()</code> and "
              "<code>loan()</code>.", ["lib:publisher.tend"], fs="b", fp=0.3, ts="t", tp=0.3),
        arrow("a_attach", "handover", "pub", "call", "attach() → epoch", "Checks the slot and both objects' tags.",
              ["lib:publisher.attach"], fs="t", fp=0.7, ts="b", tp=0.7),
        arrow("a_epoch", "handover", "sub", "signal", "epoch (atomic)", "A release store the subscriber reads.",
              ["mvp:handover"], fs="b", ts="b", bend=34),
        arrow("a_pb", "pub", "pblock", "write", "writes", "The header, the status words and the descriptors.",
              ["lib:publisher.ctor"]),
        arrow("a_pp", "pub", "pool", "write", "samples", "Through loans.", ["lib:publisher.loan"]),
        arrow("a_sd", "pblock", "sub", "read", "descriptors", "", ["lib:subscriber.take_raw"]),
        arrow("a_sp", "pool", "sub", "read", "reads", "The samples, in place.", ["lib:subscriber.take"]),
        arrow("a_ss", "sub", "sblock", "write", "returns", "Its join epoch, and the descriptors it gives back.",
              ["lib:subscription.join"]),
        arrow("a_sm", "sub", "mailbox", "write", "offers", "Takes latest-delivery offers.", ["lib:subscriber.take_raw"]),
    ],
}

CUSTOM_RENDEZVOUS = {
    "id": "custom_rendezvous", "group": "Integration", "title": "Your own memory and rendezvous",
    "lead": "Construct the four objects in memory your platform shares, wire publisher and subscriber to them, and "
            "hand subscribers over through the Rendezvous interface.",
    "when": "<p>The platform shares memory its own way, such as a hypervisor region, a static carve-out or a "
            "device's memory, or it already has a service that decides who talks to whom.</p>",
    "guarantees": [
        "The same publisher and subscriber, with the same checks: a rendezvous only decides where memory comes from "
        "and who gets which slot.",
        "An object that is not what the Config expects (another layout, version, size or kind) is refused by its "
        "tag.",
    ],
    "body": """
<p>{{API:zd::LocalDomain}} and {{API:zp::TopicServer}} are built from public parts, and so can be a rendezvous of your
own. Construct the four objects with {{API:zd::Layout::construct|Layout::construct()}}, wire a {{API:zd::Publisher}}
to the publisher's two and a {{API:zd::Subscriber}} to all four, and hand subscriber incarnations to the publisher
through the {{API:zd::Rendezvous}} interface, from the publisher's thread.</p>
<p>Isolation then depends on how you map the memory. Between parties that do not trust each other, a subscriber must
get the publisher's block and the pool read-only, and only its own block and its mailbox writable. A crashed
subscriber is reset with a {{API:zd::ProofOfDeath}} that your platform can vouch for.</p>""",
    "mvp": "examples/mvp/custom_rendezvous.cpp",
    "snippets": {
        "region": {"start": lit("class Region {"), "block": True, "comments": True, "title": "memory for one object"},
        "handover": {"start": lit("class Handover final : public zd::Rendezvous<Cfg> {"), "block": True,
                     "comments": True, "title": "a minimal rendezvous"},
        "objects": {"start": lit("Region block_memory(sizeof(L::PublisherBlock)), pool_memory(sizeof(L::Pool));"),
                    "end": lit("auto *mailbox = L::construct<L::Mailbox>(mailbox_memory.get());"),
                    "title": "the four objects"},
        "publisher": {"start": lit("Handover handover;"), "end": lit("handover.offer(0, own, mailbox);"),
                      "title": "the publisher, with its rendezvous"},
        "subscriber": {"start": lit("zd::Subscriber<Cfg>::Wiring wiring;"), "end": lit("zd::Subscriber<Cfg> sub(wiring);"),
                       "title": "the subscriber, wired by hand"},
        "join": {"start": lit("while (sub.state() != zd::SubscriberState::kServing) {"), "block": True,
                 "title": "joining"},
    },
    "blocks": custom_blocks,
    "seq": {
        "parts": [part("app", "your code"), part("pub", "Publisher"), part("ho", "Handover"), part("sub", "Subscriber")],
        "steps": [
            step("app", "app", "construct the 4 objects",
                 "<code>Layout::construct()</code> constructs an object in zeroed, suitably aligned memory and stamps "
                 "its tag: magic, kind, layout version, fingerprint of the Config, size.",
                 ["mvp:objects", "lib:layout.construct"], ["pblock", "pool", "sblock", "mailbox"]),
            step("app", "pub", "Publisher({block, pool}, options)",
                 "The publisher checks both tags and starts; the rendezvous is how it learns of subscribers.",
                 ["mvp:publisher", "lib:publisher.ctor"], ["pub", "a_pb"]),
            step("app", "ho", "offer(slot 0, own, mailbox)", "", ["mvp:publisher", "mvp:handover"], ["handover"]),
            step("app", "sub", "Subscriber(wiring)",
                 "The subscriber checks all four tags and waits: its epoch comes later through "
                 "<code>epoch_source</code>.", ["mvp:subscriber", "lib:subscriber.ctor"], ["sub"]),
            step("pub", "ho", "pending()? serve(pub)",
                 "<code>pending()</code> is asked on every <code>collect()</code> and <code>loan()</code>, so keep it "
                 "cheap. <code>serve()</code> runs in the publisher's thread.", ["lib:publisher.tend",
                                                                                 "lib:rendezvous.iface"],
                 ["pub", "handover", "a_poll"]),
            step("ho", "pub", "attach(0, own, mailbox) → epoch",
                 "<code>attach()</code> refuses a busy slot and any object whose tag is wrong, and then returns 0.",
                 ["lib:publisher.attach", "lib:layout.check"], ["handover", "pub", "a_attach"]),
            step("ho", "sub", "epoch (release store)", "", ["mvp:handover"], ["handover", "sub", "a_epoch"]),
            step("sub", "sub", "refresh(): join",
                 "The subscriber reads the epoch from <code>epoch_source</code> and quotes it in its block.",
                 ["mvp:join", "lib:subscription.join"], ["sub", "sblock", "a_ss"]),
            step("pub", "pub", "admit: serving", "", ["lib:membership.admit"], ["pub", "pblock", "a_pb"]),
        ],
    },
    "api": ["zd::Layout", "zd::Layout::construct", "zd::Layout::check", "zd::Rendezvous", "zd::Publisher::Wiring",
            "zd::Publisher::Options", "zd::Publisher::attach", "zd::Subscriber::Wiring", "zd::ProofOfDeath"],
    "tests": ["direct_attach_refuses_objects_that_are_not_what_the_layout_expects",
              "direct_a_second_subscriber_for_a_taken_slot_is_refused",
              "layout_constants_and_sizes_of_a_small_topic_are_pinned"],
    "pitfalls": [
        "<code>Layout::construct()</code> expects zeroed memory of at least <code>sizeof(Object)</code> bytes, aligned "
        "for the object (page alignment is always enough).",
        "Every party must use the same Config: its fingerprint is part of every tag.",
    ],
}

USECASES = [SLOW_SUBSCRIBER, CRASH_RECOVERY, PUBLISHER_RESTART, SEALED_PUBLISHING, ACCESS_CONTROL, CUSTOM_RENDEZVOUS]
