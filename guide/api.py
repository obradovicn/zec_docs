"""The API reference: every public declaration of zec_direct, explained.

gen.py binds each entry to the declarations the header scanner (cxxscan.py) finds, and fails when a
public declaration has no entry or an entry names nothing. Descriptions are HTML.

  E(sym, desc, members=[...], values={...}, match=None)
    sym       qualified name; namespaces may be shortened with "zd::" (zc::direct::),
              "zp::" (zc::direct::posix::) and "zi::" (zc::idl::)
    members   (name or [names], description[, match]) for the members of a class
    values    enumerator -> description, for an enum
    match     binds only the overloads whose parameter text contains it
"""

D = "zc::direct::"
P = "zc::direct::posix::"
I = "zc::idl::"


def E(sym, desc, members=(), values=None, match=None, title=None):
    sym = sym.replace("zd::", D).replace("zp::", P).replace("zi::", I)
    return {"sym": sym, "desc": desc, "members": list(members), "values": values or {},
            "match": match, "title": title}


UNITS = [
 ("configuration", "Configuration", "config/", """
<p>Everything about a topic is fixed at compile time by a <b>Config</b>: a struct with <code>static constexpr</code> members that you write.
The library fills in defaults and checks every rule once, in <code>Traits&lt;Cfg&gt;</code>; a Config that breaks a rule does not compile.</p>
<table class="compact">
<tr><th>Member</th><th>Required</th><th>Meaning</th></tr>
<tr><td><code>kSubscribers</code></td><td>yes</td><td>channel slots, 1 to 32</td></tr>
<tr><td><code>kGrant</code></td><td>yes</td><td>samples one subscriber may hold at once, at least 1</td></tr>
<tr><td><code>kWorking</code></td><td>yes</td><td>loans the publishing application may hold at once, at least 1</td></tr>
<tr><td><code>kRing</code></td><td>yes</td><td>descriptors per channel: a power of two, at least <code>kGrant</code></td></tr>
<tr><td><code>kBufferSize</code></td><td>yes</td><td>bytes per buffer: a multiple of the cache line (of the page size with <code>kSealPublished</code>)</td></tr>
<tr><td><code>kPool</code></td><td>no</td><td>buffers in the pool; default: the isolation minimum <code>kSubscribers × kGrant + kWorking</code></td></tr>
<tr><td><code>kIntegrity</code></td><td>no</td><td>the <code>Integrity</code> the publisher process is developed to; default <code>kQM</code></td></tr>
<tr><td><code>kSealPublished</code></td><td>no</td><td><code>true</code>: a published buffer is read-only for the publisher too; default <code>false</code></td></tr>
<tr><td><code>kOvercommit</code></td><td>no</td><td><code>true</code>: accept a <code>kPool</code> below the isolation minimum; default <code>false</code></td></tr>
</table>
<p>A channel that zidl generates is its own Config: <code>channels.hpp</code> writes these members into the channel's struct (see <a href="#api-unit-idl">The IDL layer</a>).</p>""", [
  E("zd::Delivery", "How a subscriber wants its samples. Each subscriber chooses when it joins (<code>Subscriber::Options::delivery</code>); one publisher serves both kinds at once.",
    values={"kQueue": "Every sample, in order. While the subscriber holds its whole grant, new samples are dropped <i>for it</i> and counted; the sample numbers show the gap.",
            "kLatest": "Only the newest sample. The publisher offers it in the pair's mailbox and withdraws an older offer that was not taken: a slow subscriber skips what it was too slow for, but <code>take()</code> always returns the newest sample published so far."}),
  E("zd::Integrity", "The integrity level a publisher process is developed to: QM or ASIL A to D. The publisher declares it in its Config (<code>kIntegrity</code>); a subscriber that requires more (<code>Subscriber::Options::zero_copy_integrity</code>) may read the topic only through checked private copies.",
    values={"kQM": "quality managed, no ASIL", "kA": "ASIL A", "kB": "ASIL B", "kC": "ASIL C", "kD": "ASIL D"}),
  E("zd::Traits", "The Config with its defaults filled in and every rule checked with <code>static_assert</code>. Every class that takes a Config instantiates it, so a broken Config fails at the first use.", [
    ("kSubscribers", "<code>Cfg::kSubscribers</code>: channel slots, 1 to 32 (a <code>Mask</code> has 32 bits)."),
    ("kGrant", "<code>Cfg::kGrant</code>: descriptors one subscriber may hold at once: posted, offered, taken, or returned but not yet collected."),
    ("kWorking", "<code>Cfg::kWorking</code>: loans the publishing application may hold at once."),
    ("kRing", "<code>Cfg::kRing</code>: descriptors per channel, a power of two of at most 32768 and at least <code>kGrant</code>."),
    ("kBufferSize", "<code>Cfg::kBufferSize</code>: bytes per buffer, a multiple of <code>kBufferAlign</code>."),
    ("kPool", "Buffers in the pool: <code>Cfg::kPool</code>, or the isolation minimum. Buffer ids are 16 bit, so fewer than 65535."),
    ("kIntegrity", "<code>Cfg::kIntegrity</code>, or <code>Integrity::kQM</code>."),
    ("kSealPublished", "<code>Cfg::kSealPublished</code>, or <code>false</code>."),
    ("kBufferAlign", "Alignment of each buffer: the page size with <code>kSealPublished</code> (single buffers can then be protected), else the cache line."),
    ("kIsolationMinimum", "<code>kSubscribers × kGrant + kWorking</code>: every subscriber's whole grant plus every loan the application may hold. When the application asks for a loan it holds fewer than <code>kWorking</code>, so the publisher finds a free buffer whatever the subscribers hold. No subscriber can then cost another one, or the publisher, a buffer."),
    ("kIsolated", "<code>kPool ≥ kIsolationMinimum</code>. A Config below the minimum does not compile unless it sets <code>kOvercommit = true</code>."),
    ("kReapBatch", "<code>min(kGrant, 8)</code>: <code>loan()</code> takes a channel's returns back once it holds this many descriptors, one cache line of used-ring entries per look, so the subscriber's writes stay off the publisher's hot path."),
  ]),
  E("zd::kTopicCapacity", "Bytes a topic name may occupy, the terminating NUL included: names have at most 95 characters."),
  E("zd::TopicNameError", "Why <code>check_topic_name()</code> rejects a name.", values={
    "kOk": "the name is valid", "kEmpty": "the name is empty", "kNotAbsolute": "it does not start with <code>/</code>",
    "kTooLong": "more than 95 characters", "kEmptySegment": "an empty segment: <code>//</code> or a trailing <code>/</code>",
    "kBadFirstChar": "a segment starts with something other than a lowercase letter",
    "kBadChar": "a character other than <code>[a-z0-9_]</code> inside a segment",
    "kSegmentTooLong": "a segment longer than 32 characters", "kTooFewSegments": "fewer than 2 segments",
    "kTooManySegments": "more than 8 segments", "kReserved": "the <code>/zc/</code> prefix belongs to the library"}),
  E("zd::to_string", "A short English description of a <code>TopicNameError</code>.", match="TopicNameError", title="to_string(TopicNameError)"),
  E("zd::TopicNameCheck", "The result of <code>check_topic_name()</code>: what is wrong, and where.", [
    ("error", "the <code>TopicNameError</code>; <code>kOk</code> for a valid name"),
    ("position", "index of the offending character or the start of the offending segment"),
    ("operator bool", "<code>true</code> when the name is valid"),
  ]),
  E("zd::kMaxSegments", "At most 8 segments per name."),
  E("zd::kMaxSegmentLength", "At most 32 characters per segment."),
  E("zd::check_topic_name", "Checks a name against the rules: <code>/segment/segment…</code> with 2 to 8 segments of <code>[a-z][a-z0-9_]*</code>, each at most 32 characters, at most 95 characters in all, and not under <code>/zc/</code>. <code>constexpr</code>: <code>TopicServer</code> and <code>TopicClient</code> check at run time, and zidl checks the topic of every channel when it checks a deployment. A name says what the data is and where it comes from; it carries no version, because the type id travels with the topic."),
  E("zd::is_valid_topic_name", "<code>check_topic_name(name)</code> as a <code>bool</code>."),
 ]),

 ("publishing", "Publishing", "communication/publisher.hpp", """
<p>A <code>Publisher</code> owns the topic's pool. The application borrows a buffer with <code>loan()</code>, writes the sample into it and hands it to the subscribers with
<code>publish()</code>; the subscribers read that same buffer. The publisher keeps all its bookkeeping in its own process memory, where no subscriber can reach it.
A Publisher and its Loans belong to one thread at a time.</p>""", [
  E("zd::PublishStatus", "What <code>publish()</code> did with a sample.", values={
    "kDelivered": "at least one addressed subscriber got it",
    "kNoReceivers": "nobody addressed was serving with grant left; the buffer went straight back to the pool",
    "kRefused": "API misuse (counted in <code>misuse()</code>); the loan stays with the caller"}),
  E("zd::PublishResult", "The result of <code>publish()</code>. <code>[[nodiscard]]</code>: ignoring it is a decision, spelled <code>(void)</code>.", [
    ("status", "the <code>PublishStatus</code>"),
    ("receivers", "how many subscribers got the sample"),
    ("operator bool", "<code>true</code> for <code>kDelivered</code>"),
  ]),
  E("zd::Publisher", "The publisher of one topic. It owns the pool, decides who gets which sample, and keeps every record in its own memory. Normally made by a rendezvous: <code>LocalDomain::publisher()</code> or <code>TopicServer::publisher()</code>. Not copyable; one thread at a time.", [
    (["Block", "Pool", "SubscriberBlock", "Mailbox"], "The <code>Layout&lt;Cfg&gt;</code> objects it works with."),
    ("kSlots", "<code>Traits&lt;Cfg&gt;::kSubscribers</code>."),
    ("kEveryone", "The mask of all slots: the default address of <code>publish()</code>."),
    ("Publisher", "Checks the tags of its objects, takes the next incarnation number from the block's header, closes every channel (epochs continue from the previous publisher), and puts every buffer on the free list. When an object is not what the layout expects, <code>ok()</code> is <code>false</code> and every call does nothing."),
    ("~Publisher", "Marks the block closed and every serving channel stopped, then wakes sleeping subscribers: they take what was delivered, then see <code>kPublisherGone</code>. Destroy the publisher before the rendezvous whose objects it uses."),
    ("ok", "<code>false</code> when its objects were refused at construction."),
    ("loan", "A writable buffer of the pool, or an empty <code>Loan</code> when <code>kWorking</code> loans are already out (misuse) or the pool is empty, which only an overcommitted pool can be. Also serves the rendezvous and takes returns back in batches of <code>kReapBatch</code>."),
    ("publish", "Hands <code>size</code> bytes of the loan to every subscriber in <code>to</code> that is serving and has grant left, and wakes those that sleep. Consumes the loan unless the call is refused: an empty or foreign loan, or a size of 0 or more than <code>kBufferSize</code>."),
    ("collect", "Serves the rendezvous, takes back everything subscribers returned, admits subscribers that joined, and closes channels whose subscriber left. <code>loan()</code> does the same, but takes returns only in batches. Call it to bring the statistics up to date and, when publishing rarely, now and then so that joins and leaves are served."),
    ("attach", "Attaches a fresh subscriber incarnation to a free slot: its own block (read-only for the publisher) and the pair's mailbox, both freshly constructed. Returns the epoch the subscriber must quote to join, or 0 when the slot is taken or an object is not what it should be. Called by a rendezvous."),
    ("reset", "Closes a slot whose incarnation is proven gone, and takes back everything it held. A proof for another epoch is ignored. Returns whether the slot was reset."),
    ("slot_free", "No incarnation is attached to the slot (closed or faulted): <code>attach()</code> may use it."),
    ("phase", "The slot's <code>ChannelPhase</code>."),
    ("epoch", "The epoch of the slot's current or last incarnation."),
    ("delivery", "The delivery the slot's subscriber asked for when it joined."),
    ("held", "Descriptors the slot's subscriber holds: posted, offered, taken, or returned but not yet collected. Exact after <code>collect()</code>."),
    ("stats", "The slot's <code>ChannelStats</code>."),
    ("serving", "Mask of the slots whose subscriber is joined and served."),
    ("free_buffers", "Buffers on the free list."),
    ("loans_out", "Loans the application holds."),
    ("misuse", "The publisher's <code>MisuseLog</code>."),
    ("incarnation", "This publisher's number on its block: 1 for the first publisher, 2 after a restart, and so on."),
    ("check_invariants", "Buffer conservation and grant accounting: every buffer is free, loaned or held, and every count agrees. Cheap enough for tests."),
  ]),
  E("zd::Publisher::Wiring", "The publisher's own objects, constructed with <code>Layout::construct()</code> and mapped writable.", [
    ("block", "the <code>PublisherBlock</code>"), ("pool", "the <code>Pool</code>")]),
  E("zd::Publisher::Options", "How the publisher presents itself.", [
    ("topic", "the topic name, written into the block's header for diagnostics"),
    ("type_id", "identity of the sample type, written into the header; a subscriber that expects another non-zero type refuses to join. 0: untyped"),
    ("on_misuse", "the misuse policy"),
    ("rendezvous", "where new subscribers come from; served by <code>collect()</code> and <code>loan()</code>. <code>nullptr</code>: attach subscribers yourself"),
  ]),
  E("zd::Publisher::Loan", "A writable buffer lent to the application. Move-only. A loan that is neither published nor cancelled goes back to the pool when it is destroyed.", [
    ("Loan", "An empty loan; or a move, which leaves the source empty."),
    ("operator=", "Move assignment: gives back what the target held, then takes over the source's buffer."),
    ("~Loan", "Gives the buffer back unpublished."),
    ("operator bool", "<code>true</code> while it holds a buffer."),
    ("data", "The buffer: <code>kBufferSize</code> writable bytes, aligned to <code>kBufferAlign</code>."),
    ("capacity", "<code>kBufferSize</code>."),
    ("cancel", "Gives the buffer back unpublished; the loan becomes empty."),
  ]),
  E("zd::ChannelStats", "What the publisher counted for one slot (<code>Publisher::stats()</code>). The first five restart with every incarnation; the last two count over the slot's life.", [
    ("offered", "samples addressed to the subscriber"),
    ("delivered", "of these, posted to it or offered in its mailbox"),
    ("dropped", "not delivered because it held its whole grant"),
    ("superseded", "latest delivery: replaced by a newer sample before it took them"),
    ("returned", "descriptors it gave back"),
    ("incarnations", "incarnations of the slot so far"),
    ("faults", "incarnations cut off for breaking the protocol"),
  ]),
 ]),

 ("subscribing", "Subscribing", "communication/subscriber.hpp", """
<p>A <code>Subscriber</code> is one subscriber incarnation of one channel. It reads samples in place, through the publisher's read-only pool, and gives them back
through a ring that only it writes. A Subscriber and its Samples belong to one thread at a time. Normally made by a rendezvous:
<code>LocalDomain::subscribe()</code> or <code>TopicClient</code>.</p>""", [
  E("zd::SubscriberStats", "What a subscriber counted itself (<code>Subscriber::stats()</code>).", [
    ("received", "samples taken"),
    ("skipped", "gaps in the sample numbers: samples dropped while its grant was full, or (latest) superseded"),
    ("bad_descriptors", "descriptors that named no whole buffer: given back unread"),
    ("out_of_order", "sample numbers that did not increase"),
  ]),
  E("zd::ChannelCounters", "What the publisher counted for this channel, read from its block (<code>Subscriber::counters()</code>). Losses after the last sample taken show up here before they show up in <code>skipped</code>.", [
    ("dropped", "samples not delivered because the grant was full"),
    ("superseded", "latest delivery: offers replaced before they were taken"),
  ]),
  E("zd::CopyInfo", "What <code>take_copy()</code> copied.", [
    ("size", "bytes of the sample; may exceed what fit into the destination"),
    ("seq", "the sample's number"), ("skipped", "samples missed right before it"),
  ]),
  E("zd::Subscriber", "One subscriber incarnation of one channel. Not copyable; one thread at a time.", [
    (["Block", "Pool", "SubscriberBlock", "Mailbox"], "The <code>Layout&lt;Cfg&gt;</code> objects it works with."),
    ("Subscriber", "Checks its objects, announces its delivery and wake-up wishes in its own block, and joins as soon as the publisher is there: a subscriber may start first. When an object is wrong, or the rendezvous set <code>Wiring::refusal</code>, <code>state()</code> is <code>kRefused</code>."),
    ("~Subscriber", "Empties its live Samples (their buffers stay with this incarnation until it leaves), announces the leave, and tells the rendezvous."),
    ("take", "Queue delivery: the next sample in order. Latest delivery: the newest. Read in place; the buffer goes back when the <code>Sample</code> is destroyed or released. Empty when nothing waits, when the channel does not serve (it re-reads the lifecycle then), or when zero copy is forbidden for this publisher (misuse)."),
    ("take_copy", "Copies the next (queue) or newest (latest) sample into private memory and gives the buffer back at once. Allowed for every publisher integrity: check the copy, which the publisher can no longer change."),
    ("has_sample", "The channel serves and a delivered sample waits."),
    ("wait_for", "Blocks until a sample waits, at most <code>timeout</code>. Sleeps on a futex when joined with <code>Options::wakeups</code>, polls otherwise. <code>false</code> when the time ran out or the channel will never deliver again (see <code>state()</code>)."),
    ("leave", "Leaves the channel. Deferred until every <code>Sample</code> is released, so that no sample changes while it is still read."),
    ("refresh", "Re-reads the lifecycle words and returns the new state. <code>take()</code> does this whenever it finds nothing."),
    ("state", "The <code>SubscriberState</code>."),
    ("refusal", "Why the join was refused, when <code>state()</code> is <code>kRefused</code>."),
    ("slot", "Its slot: the one it asked for, or the one the rendezvous gave it. <code>LocalDomain::kSlots</code> when <code>subscribe()</code> found no free slot."), ("epoch", "The epoch it joined with; 0 while it does not know it yet."),
    ("delivery", "The delivery it asked for."),
    ("publisher_integrity", "The integrity the publisher declared; known once the subscriber has met the publisher."),
    ("zero_copy_allowed", "Whether <code>take()</code> is allowed: the publisher's integrity is at least <code>Options::zero_copy_integrity</code>."),
    ("stats", "Its <code>SubscriberStats</code>."),
    ("refused_releases", "Releases its ring refused: a descriptor given back twice, or one it did not hold."),
    ("misuse", "Its <code>MisuseLog</code>."),
    ("counters", "The publisher's <code>ChannelCounters</code> for this channel."),
  ]),
  E("zd::Subscriber::Wiring", "The objects of one subscriber incarnation, as a rendezvous hands them over.", [
    ("block", "the publisher's block, read-only"), ("pool", "the pool, read-only"),
    ("own", "this incarnation's own block, freshly constructed; only it writes it"),
    ("mailbox", "the pair's mailbox, freshly constructed"), ("slot", "the slot it was attached to"),
    ("epoch", "the epoch from <code>Publisher::attach()</code>, when already known"),
    ("epoch_source", "or where the rendezvous stores the epoch later; the subscriber joins once it is non-zero"),
    ("on_close", "called by the destructor: rendezvous bookkeeping"), ("context", "the argument of <code>on_close</code>"),
    ("refusal", "set by a rendezvous that cannot serve this incarnation: it starts refused"),
  ]),
  E("zd::Subscriber::Options", "How the subscriber wants to be served.", [
    ("delivery", "<code>kQueue</code> (default) or <code>kLatest</code>"),
    ("wakeups", "allow <code>wait_for()</code> to sleep; default: poll"),
    ("type_id", "0: accept any type; else join only a publisher of this type"),
    ("zero_copy_integrity", "<code>take()</code> needs a publisher of at least this integrity; below it only <code>take_copy()</code> is allowed. Default: <code>kQM</code>, every publisher"),
    ("on_misuse", "the misuse policy"),
  ]),
  E("zd::Subscriber::Sample", "A sample read in place. Move-only; gives its buffer back when it is destroyed or released. A Sample that outlives its Subscriber becomes empty.", [
    ("Sample", "Constructed in place by <code>take()</code>; or a move, which leaves the source empty."),
    ("operator=", "Move assignment: releases what the target held, then takes over the source."),
    ("~Sample", "Releases the buffer."), ("operator bool", "<code>true</code> while it holds a buffer."),
    ("data", "The sample's first byte, in the publisher's buffer, read-only."), ("size", "The sample's size in bytes."),
    ("seq", "The sample's number on this channel, from 1."), ("skipped", "Samples this subscriber missed right before this one."),
    ("release", "Gives the buffer back now; the Sample becomes empty."),
  ]),
  E("zd::Subscriber::Sample::Key", "Passkey: only a <code>Subscriber</code> can make Samples."),
  E("zd::SubscriberState", "Where a subscriber stands. Only <code>kJoining</code> and <code>kServing</code> can change; every other state is final: destroy the Subscriber and subscribe again for a new incarnation.", values={
    "kJoining": "waiting for the publisher to serve this incarnation", "kServing": "samples flow",
    "kRevoked": "the publisher closed or cut off this incarnation",
    "kPublisherGone": "the publisher shut down, and everything it delivered was taken; or it restarted",
    "kRefused": "could not join: see <code>refusal()</code>",
    "kBroken": "the publisher posted something impossible", "kLeft": "left gracefully"}),
  E("zd::Refusal", "Why a join was refused.", values={
    "kNone": "not refused",
    "kSlotBusy": "<code>LocalDomain</code>: another Subscriber object holds the slot asked for; asked for any slot, every slot is held",
    "kBadObjects": "an object is missing or not what the layout expects",
    "kNotReady": "reserved; a subscriber now waits for its publisher instead",
    "kTypeMismatch": "the publisher publishes another type"}),
  E("zd::to_string", "A short English name of a <code>SubscriberState</code>.", match="SubscriberState", title="to_string(SubscriberState)"),
 ]),

 ("threads", "Rendezvous between threads", "rendezvous/local_domain.hpp", """
<p>A rendezvous brings a publisher and its subscribers together: it owns the shared objects and attaches new subscriber incarnations to free slots.
<code>LocalDomain</code> does it for threads of one process.</p>""", [
  E("zd::LocalDomain", "Owns the objects of one topic for a publisher thread and subscriber threads of the same process. Every subscriber incarnation gets freshly constructed objects; they are recycled only once the publisher has let go of them and the Subscriber is destroyed. Implements <code>Rendezvous</code>.", [
    ("PublisherT", "<code>Publisher&lt;Cfg&gt;</code>."), ("SubscriberT", "<code>Subscriber&lt;Cfg&gt;</code>."),
    ("kSlots", "<code>Traits&lt;Cfg&gt;::kSubscribers</code>."),
    ("LocalDomain", "Allocates the publisher's block and pool (page-aligned, zeroed) and constructs them. <code>topic</code> and <code>type_id</code> go to the publisher's header."),
    ("~LocalDomain", "Frees everything. Every Publisher and Subscriber of the domain must be gone by now."),
    ("publisher", "A Publisher on the domain's objects with the domain as its rendezvous. One at a time; a later one is a restart: a new incarnation."),
    ("subscribe", "A new subscriber incarnation, from any thread. <code>subscribe(options)</code> takes the lowest slot that no Subscriber object holds, and the subscriber's <code>slot()</code> tells which. <code>subscribe(slot, options)</code> takes the slot named: for subscribers the publisher addresses by slot. Refused with <code>kSlotBusy</code> while another Subscriber object holds the slot asked for, or when every slot is held (its <code>slot()</code> is then <code>kSlots</code>). <code>Options::type_id</code> 0 means the domain's type. It joins once the publisher's <code>collect()</code> has attached it."),
    ("pending", "Rendezvous interface: a subscriber waits to be attached, or one was destroyed."),
    ("serve", "Rendezvous interface, called from the publisher's thread: attaches waiting incarnations and resets the slots of destroyed Subscribers. In one process a destroyed Subscriber is proof enough that the incarnation is gone."),
    ("block", "The publisher's block, for diagnostics."),
  ]),
 ]),

 ("processes", "Rendezvous between processes", "rendezvous/", """
<p>Between processes (Linux) the publisher runs a <code>TopicServer</code> and every subscriber process a <code>TopicClient</code>. They meet on an abstract UNIX
socket named after the topic and exchange only file descriptors: every object is a memfd sealed against resizing, and every party is given write access only to what it writes.
The objects are not write-sealed yet, so this holds against faults, not against a process that deliberately opens a received object anew, writable (see Limits).</p>""", [
  E("zp::TopicServer", "The publisher process's rendezvous. Creates the block and pool as sealed memfds and listens on the topic's socket. Admits a subscriber process after checking its Hello (magic, layout fingerprint, type) and its credentials, maps the process's own block read-only, creates the pair's mailbox, and sends block and pool read-only. Identifies each subscriber process by a pidfd (taken from the socket itself where the kernel offers <code>SO_PEERPIDFD</code>), and resets its slot with a verified proof once the process has exited. Never blocks on a client. Implements <code>Rendezvous</code>.", [
    ("PublisherT", "<code>Publisher&lt;Cfg&gt;</code>."), ("kSlots", "<code>Traits&lt;Cfg&gt;::kSubscribers</code>."),
    ("TopicServer", "Creates the objects and binds the socket. <code>ok()</code> is <code>false</code> (see <code>error()</code>) for an invalid name, when the objects cannot be created, or when the name is already bound: the topic is served."),
    ("ok", "<code>true</code> when it serves the topic."), ("error", "What went wrong at construction."),
    ("wiring", "The publisher's objects, for a Publisher you construct yourself."),
    ("publisher", "A Publisher with this server as its rendezvous."),
    ("publisher_options", "The options <code>publisher()</code> uses. Set <code>rendezvous</code> to <code>nullptr</code> and call <code>serve()</code> yourself to keep every socket call off the publisher's hot path."),
    ("pending", "Rendezvous interface: <code>true</code> on the first call and then every <code>Options::poll_every</code>-th, so that <code>loan()</code> and <code>collect()</code> stay cheap."),
    ("serve", "Rendezvous interface: resets the slots of subscriber processes that exited, accepts new connections, and runs the handshakes that are ready; a handshake that takes too long is dropped."),
    ("clients", "Subscriber processes attached now."),
    ("listen_fd", "The listening socket, for an event loop that wants to call <code>serve()</code> when it is readable."),
  ]),
  E("zp::TopicServer::Options", "How the server admits subscriber processes.", [
    ("type_id", "the topic's type; a client that asks for another non-zero type is refused. 0: any"),
    ("allow", "who may subscribe: called with the peer's <code>ucred</code> (pid, uid, gid) from <code>SO_PEERCRED</code>. Default (<code>nullptr</code>): processes of the server's effective user"),
    ("allow_context", "the second argument of <code>allow</code>"),
    ("poll_every", "<code>pending()</code> makes system calls only every n-th call; default 64"),
    ("handshake_timeout", "how long a connection may take to send its Hello; default 1 s"),
  ]),
  E("zp::TopicClient", "The subscriber process's rendezvous. Creates its own sealed <code>SubscriberBlock</code>, connects to the topic's socket, sends Hello with that block read-only, and maps what the Welcome brings: the publisher's block and pool read-only, and the pair's mailbox read-write. Not copyable.", [
    ("SubscriberT", "<code>Subscriber&lt;Cfg&gt;</code>."),
    ("TopicClient", "Connects, retrying until <code>Options::timeout</code>, and makes the Subscriber. <code>status()</code> says how it went."),
    ("ok", "<code>status() == Handshake::kOk</code>."), ("status", "The outcome of the handshake."),
    ("subscriber", "The Subscriber. Valid only when <code>ok()</code>."),
    ("slot", "The slot it was given."), ("block", "The publisher's block, read-only, for diagnostics."),
    ("publisher_alive", "<code>false</code> once the publisher process closed the connection: it exited, or it ended this incarnation. Take what is left, then connect again."),
  ]),
  E("zp::TopicClient::Options", "How to connect.", [
    ("subscriber", "the Subscriber's options; <code>type_id</code> is also sent to the server"),
    ("slot", "the slot to ask for, or <code>kAnySlot</code> (default)"),
    ("timeout", "how long to wait for the publisher and for its answer; default 2 s"),
  ]),
  E("zp::kAnySlot", "Asks a <code>TopicServer</code> for any free slot."),
  E("zp::Handshake", "The outcome of a <code>TopicClient</code>'s handshake.", values={
    "kOk": "joined", "kBadName": "the topic name breaks the naming rules",
    "kNoServer": "nobody served the topic within the timeout", "kTimeout": "the server did not answer in time",
    "kProtocol": "a malformed message", "kLayoutMismatch": "the layout fingerprints differ: a Config that gives another layout, or another layout version",
    "kTypeMismatch": "another sample type", "kDenied": "the server's access rule refused this process",
    "kNoSlot": "no free slot, or the requested one is taken",
    "kBadObjects": "an object is missing, unsealed, too small or untagged"}),
  E("zp::to_string", "A short English description of a <code>Handshake</code>.", match="Handshake", title="to_string(Handshake)"),
 ]),

 ("idl", "The IDL layer", "idl/io.hpp, idl/plain.hpp, idl/columns.hpp, idl/crc32c.hpp", """
<p><code>zc::idl</code> is what the code zidl generates is built from (see <a href="#idl">IDL</a>). It uses only the
public API of <code>zc::direct</code>: a <code>Writer</code> is a <code>TopicServer</code> with its <code>Publisher</code>,
a <code>Reader</code> a <code>TopicClient</code> with its <code>Subscriber</code>. On top it adds what a deployment
states: which uid may join which slot, the history a late subscriber gets, a CRC after a sample, and for each
subscriber how it takes a sample and what the sample must pass first. You do not write these types: the generated
<code>&lt;app&gt;/io.hpp</code> declares a class <code>Io</code> with one member per publisher and subscriber of the
app.</p>
<pre class="code mini">#include "ground_filter/io.hpp"                    // generated for the deployment this build is for

ground_filter::Io io;                              // connects every subscriber of the app
if (auto scan = io.ground_input.wait_for(100ms))   // a Taken: in place, or a checked private copy
  use(scan->points().position_z());               // through the view the generator wrote</pre>
<p>A channel in plain C, the representation every model has, carries the model's struct: lists, texts, maps and
optionals are the fixed-size containers below. A channel in a representation of its own carries columns, which the
generated views reach through <code>Column</code> and <code>SortedMap</code>.</p>""", [
  E("zi::Options", "What every Writer and Reader of an <code>Io</code> shares.", [
    ("topic_prefix", "Put before every topic name, e.g. <code>\"/test42\"</code>, so that runs of one deployment do not meet: tests, several instances."),
    ("same_user", "Also admit processes of this process's user, to any slot, whatever the slot table says: for tests and development, where every process runs as one user."),
    ("timeout", "How long a Reader waits for its publisher when it connects."),
    ("clock", "Now, in nanoseconds, on the clock of the models' time fields: what <code>max_age</code> compares with. Default <code>monotonic_ns</code>."),
    ("on_misuse", "The misuse policy of every Publisher and Subscriber underneath."),
  ]),
  E("zi::monotonic_ns", "<code>CLOCK_MONOTONIC</code> in nanoseconds: the default <code>Options::clock</code>."),
  E("zi::Writer", "Publishes one channel of a deployment. It owns the topic's <code>TopicServer</code> and its <code>Publisher</code>: the Config is the generated channel struct, the type id its layout id. The server's allow callback admits only the uids of the channel's slot table (and this user with <code>Options::same_user</code>). <code>View</code> is the model's struct in plain C, or the generated writer view. Non-copyable, non-movable; one thread.", [
    ("kServeEvery", "<code>loan()</code> serves joins at most this often: 10 ms."),
    ("Writer", "Creates the topic's shared objects and its socket. Check <code>ok()</code>."),
    ("ok", "<code>true</code> when the topic exists and the publisher could use its objects."),
    ("connected", "<code>true</code>: the deployment connects this end (see <code>UnconnectedWriter</code>)."),
    ("error", "Why it is not <code>ok()</code>; empty when it is."),
    ("loan", "A buffer to write, or an empty <code>Loan</code> when the Writer is not <code>ok()</code> or <code>working</code> loans are out. Serves joins first when the last serve is <code>kServeEvery</code> ago."),
    ("publish", "Writes the CRC after the sample (a channel with <code>crc = true</code>), gives subscribers that joined since the last call the history, keeps the sample in it (a channel with <code>history</code>), and publishes the sample to every subscriber. The size is always the sample's (and its CRC)."),
    ("collect", "Serves joins and leaves now, takes back what subscribers returned, and gives subscribers that joined the history. Call it now and then when you publish rarely."),
    ("publisher", "The <code>Publisher</code> underneath: statistics, <code>serving()</code>, or a sample that bypasses the Writer."),
    ("server", "The <code>TopicServer</code> underneath."),
  ]),
  E("zi::Writer::Loan", "A sample under construction in a buffer of the pool. Move-only; given back unpublished when destroyed. <code>loan()</code> does not clear the buffer: write every field, as the deployment's model says.", [
    ("operator bool", "<code>true</code> while it holds a buffer."),
    (["operator->", "operator*"], "The view: the model's struct in place, or the generated writer view over the buffer."),
    ("cancel", "Gives the buffer back unpublished."),
  ]),
  E("zi::Reader", "Subscribes to one channel as its generated <code>Setup</code> states: the slot it asks for, delivery, <code>hold</code>, wakeups, how it takes a sample (<code>Take</code>) and the checks a sample passes before the application sees it (<code>Verdict</code>). Connects when constructed. <code>View</code> is the model's struct in plain C, or the generated reader view. Non-copyable, non-movable; one thread.", [
    ("Reader", "Connects to the topic, waiting at most <code>Options::timeout</code> for its publisher. Check <code>ok()</code>."),
    ("connect", "Connects again: when the publisher was not there in time, or has restarted. <code>false</code> while a sample is held."),
    ("ok", "<code>true</code> when the handshake succeeded."),
    ("connected", "<code>true</code>: the deployment connects this end (see <code>UnconnectedReader</code>)."),
    ("status", "The handshake's outcome, a <code>posix::Handshake</code>."),
    ("error", "<code>status()</code> in words; empty when <code>ok()</code>."),
    ("take", "The next (queue) or newest (latest) sample that passes the checks, or an empty <code>Taken</code>: when there is none, or while <code>hold</code> samples are held. A sample that fails is given back at once and counted in <code>rejected()</code>."),
    ("wait_for", "<code>take()</code>, waiting at most <code>timeout</code> for a sample that passes the checks; sleeps when the setup has wakeups."),
    ("rejected", "The samples given back unseen, by verdict."),
    ("subscriber", "The <code>Subscriber</code> underneath, when <code>ok()</code>: state, statistics, <code>zero_copy_allowed()</code>."),
  ]),
  E("zi::Reader::Taken", "A sample to read: in the publisher's buffer, or in a private copy that the publisher cannot reach. Move-only; gives the sample back when destroyed, which must happen before its Reader is destroyed. Empty when there was none.", [
    ("Taken", "Takes over another Taken's sample."), ("operator=", "Gives its own sample back, then takes over the other's."),
    ("~Taken", "Gives the sample back."), ("operator bool", "<code>true</code> while it holds a sample."),
    (["operator->", "operator*"], "The view, read-only: the model's struct, or the generated reader view, whose counts were read once."),
    ("seq", "The sample's number in this slot, from 1."), ("skipped", "Samples missed right before it."),
    ("release", "Gives the sample back now."),
  ]),
  E("zi::Take", "How a Reader takes a sample. zidl derives it from the integrity of publisher and subscriber, the subscriber's <code>snapshot</code> and <code>read</code>, and the channel's representation.", values={
    "kInPlace": "Reads the publisher's buffer: a subscriber of the publisher's integrity or below, or one above it on a transport that seals.",
    "kSnapshot": "Copies the whole sample into private memory (<code>take_copy()</code>), then checks the copy. The gate of the library stays closed: <code>take()</code> would be refused.",
    "kPartialSnapshot": "Takes the sample in place, copies the header and then, for each column it reads, as many elements as the copied header counts, at most the capacity; gives the buffer back, then checks the copy. For a channel in a representation of its own, a subscriber that states <code>read</code> and checks no CRC. Its <code>zero_copy_integrity</code> is the publisher's level, since it copies through <code>take()</code>."}),
  E("zi::Region", "A column, or the keys or the values of a map, that a partial snapshot copies.", [
    ("count_at", "where its count is in the header"), ("offset", "where it starts in the sample"),
    ("capacity", "elements, at most"), ("bits", "per element"),
  ]),
  E("zi::Verdict", "What a Reader decides about a sample before the application sees it. The generated <code>Setup::check()</code> returns it; the Reader checks size and CRC itself.", values={
    "kOk": "the application gets the sample",
    "kMalformed": "the wrong size, a count or length above its capacity, a bool that is neither 0 nor 1, or map keys out of order: always checked",
    "kCrc": "the CRC after the sample does not match it: <code>validation.crc</code>",
    "kAge": "its time field is more than <code>max_age</code> before now, or after now: <code>validation.max_age</code>",
    "kRange": "a value it reads is outside the model's range, or an enum holds an unknown code: <code>validation.range</code>"}),
  E("zi::Rejected", "The samples a Reader gave back unseen, by verdict.", [
    ("malformed", "<code>Verdict::kMalformed</code>"), ("crc", "<code>Verdict::kCrc</code>"),
    ("age", "<code>Verdict::kAge</code>"), ("range", "<code>Verdict::kRange</code>"),
  ]),
  E("zi::SlotByUid", "One entry of a channel's generated slot table: which uid may join, and in which slot.", [
    ("uid", "the process's uid, from the deployment"), ("slot", "the slot its Reader asks for"),
  ]),
  E("zi::UnconnectedWriter", "An end that the deployment leaves unconnected: its channel is not declared there, or travels on a transport zidl does not generate code for yet. It compiles as a <code>Writer</code> does, so that one app builds for every deployment, and nothing reaches it.", [
    ("UnconnectedWriter", "Does nothing."), ("ok", "<code>true</code>: nothing failed."),
    ("connected", "<code>false</code>."), ("error", "Empty."), ("loan", "An empty <code>Loan</code>, always."),
    ("publish", "<code>kNoReceivers</code>."), ("collect", "Does nothing."),
  ]),
  E("zi::UnconnectedWriter::Loan", "Always empty.", [
    ("operator bool", "<code>false</code>."), (["operator->", "operator*"], "Do not call: there is no buffer."),
    ("cancel", "Does nothing."),
  ]),
  E("zi::UnconnectedReader", "The subscriber's counterpart of <code>UnconnectedWriter</code>.", [
    ("UnconnectedReader", "Does nothing."), ("ok", "<code>true</code>."), ("connected", "<code>false</code>."),
    ("error", "Empty."), ("take", "An empty <code>Taken</code>, always."),
    ("wait_for", "Sleeps for <code>timeout</code>, then returns an empty <code>Taken</code>: nothing comes in time."),
    ("rejected", "All zero."),
  ]),
  E("zi::UnconnectedReader::Taken", "Always empty.", [
    ("operator bool", "<code>false</code>."), (["operator->", "operator*"], "Do not call: there is no sample."),
    ("seq", "0."), ("skipped", "0."), ("release", "Does nothing."),
  ]),
  E("zi::List", "At most <code>N</code> items of <code>T</code> in plain C: a count and room for the maximum, so a sample has a fixed size and no pointers. Trivially copyable and standard layout.", [
    ("count", "the number of items; a reader never trusts it beyond <code>N</code>"), ("items", "room for <code>N</code>"),
    ("capacity", "<code>N</code>"),
    ("view", "The items the count names, at most <code>N</code>: the count is read once."),
    ("resize", "Sets the count; <code>false</code>, and nothing changed, above <code>N</code>."),
  ]),
  E("zi::Text", "At most <code>N</code> characters in plain C: a length and room for <code>N</code>; not NUL-terminated.", [
    ("length", "the number of characters"), ("chars", "room for <code>N</code>"), ("capacity", "<code>N</code>"),
    ("view", "A <code>std::string_view</code> of at most <code>N</code> characters: the length is read once."),
    ("assign", "Copies a text; <code>false</code>, and nothing changed, when it is longer than <code>N</code>."),
  ]),
  E("zi::Map", "At most <code>N</code> entries in plain C, kept in ascending key order: a count and room for the maximum.", [
    ("count", "the number of entries"), ("entries", "room for <code>N</code>"), ("capacity", "<code>N</code>"),
    ("view", "The entries the count names, at most <code>N</code>."), ("clear", "No entries."),
    ("insert", "Appends an entry; <code>false</code>, and nothing changed, when the map is full or the key is not above the last."),
    ("find", "The value of a key, by binary search, or <code>nullopt</code>."),
  ]),
  E("zi::Map::Entry", "One entry of a <code>Map</code>.", [("key", "the key"), ("value", "its value")]),
  E("zi::Optional", "A value, or none, in plain C: a flag and the value.", [
    ("present", "whether there is a value"), ("value", "the value; meaningful when <code>present</code>"),
    ("set", "Stores a value."), ("reset", "No value."),
    ("get", "The value, or <code>nullopt</code>. Reads the flag as a byte: any byte but 0 means present."),
  ]),
  E("zi::Span", "A read-only run of elements: <code>std::span</code> is C++20.", [
    ("Span", "Empty, or <code>size</code> elements at <code>data</code>."), ("data", "The first element."),
    ("size", "The number of elements."), ("empty", "<code>size() == 0</code>."), ("operator[]", "Element <code>i</code>, unchecked."),
    (["begin", "end"], "For range-based <code>for</code>."),
  ]),
  E("zi::IsAccessor", "<code>true</code> for a view zidl generates for a representation of its own (it declares <code>kAccessor</code>), <code>false</code> for a plain C struct, which is its own view. Writer and Reader choose with it how they reach a sample."),
  E("zi::byte_of", "The byte of a <code>bool</code> in a sample, read once. The generated checks reject a byte that is neither 0 nor 1, which C++ may not read as a <code>bool</code>."),
  E("zi::Column", "The column of one field of a list, in a representation of its own: element <code>i</code> at a fixed offset. A <code>Column&lt;E&gt;</code> writes and spans the capacity; a <code>Column&lt;const E&gt;</code> reads and spans the count its view read once. <code>E</code> is an arithmetic type, <code>bool</code> (a byte), <code>Unorm8</code>, <code>Unorm16</code> or <code>Bit</code>.", [
    ("Value", "What an element is to the code: the arithmetic type, <code>bool</code>, or <code>float</code> for a unorm."),
    ("Ref", "Element <code>i</code> of a writable column, to read or to assign."),
    ("Column", "<code>size</code> elements at <code>base</code>."), ("size", "The elements it spans."),
    ("operator[]", "Element <code>i</code>, below <code>size()</code>: a <code>Ref</code>, or the value for a read-only column."),
  ]),
  E("zi::Column::Ref", "Element <code>i</code> of a writable column: <code>z[i] = 1.5f</code>, <code>if (valid[i])</code>.", [
    ("operator Value", "The element's value."), ("operator=", "Stores a value, or the value of another element."),
  ]),
  E("zi::SortedMap", "A map in two columns, keys ascending, its count in the header. A <code>SortedMap&lt;K, V&gt;</code> writes; a <code>SortedMap&lt;const K, const V&gt;</code> reads, with the count its view read once.", [
    ("Key", "What a key is to the code."), ("Value", "What a value is to the code."),
    ("SortedMap", "Over a count, a key column and a value column."), ("size", "The entries, at most the capacity."),
    ("key", "Key <code>i</code>."), ("value", "Value <code>i</code>."), ("find", "The value of a key, by binary search, or <code>nullopt</code>."),
    ("clear", "No entries. <code>loan()</code> does not clear a sample: clear the map before the first <code>insert()</code>."),
    ("insert", "Appends an entry; <code>false</code>, and nothing changed, when the map is full or the key is not above the last."),
  ]),
  E("zi::Encoding", "How an element is stored, and what it is to the code: an arithmetic type as it is, <code>bool</code> in a byte, a unorm as an integer, <code>Bit</code> as one bit of a byte.", [
    ("Value", "What an element is to the code."), ("get", "Element <code>i</code> of the column at <code>base</code>."),
    ("set", "Stores element <code>i</code>. A unorm rounds to the nearest code and stores a value outside 0..1 (or NaN) as the nearer end."),
  ]),
  E("zi::Unorm8", "A real in 0..1 in 8 bits: 0 is 0, 255 is 1.", [("Stored", "<code>std::uint8_t</code>")]),
  E("zi::Unorm16", "A real in 0..1 in 16 bits.", [("Stored", "<code>std::uint16_t</code>")]),
  E("zi::Bit", "A bool in one bit: a column packs 8 to a byte, the first in the lowest bit."),
  E("zi::column_bytes", "The bytes a column of <code>n</code> elements of <code>E</code> takes."),
  E("zi::load", "A value at a byte address, by <code>memcpy</code>: no alignment or aliasing assumed."),
  E("zi::store", "Stores a value at a byte address, by <code>memcpy</code>."),
  E("zi::load_count", "A count in the header: read once (<code>load_once</code>), and never above the capacity, so that a loop over a column cannot run past it."),
  E("zi::load_text", "An inline text: a length byte, read once and bounded by the capacity, then the characters."),
  E("zi::store_text", "Stores an inline text; <code>false</code>, and nothing written, when it is longer than the capacity."),
  E("zi::load_optional", "An optional real that stores \"absent\" as NaN: the value, or <code>nullopt</code>."),
  E("zi::store_optional", "Stores an optional real: <code>nullopt</code> as NaN."),
  E("zi::crc32c", "CRC-32C (Castagnoli), as iSCSI and ext4 use it: <code>crc32c(\"123456789\", 9) == 0xE3069283</code>. A channel with <code>crc = true</code> carries it in the 4 bytes after each sample."),
 ]),

 ("membership", "Membership and recovery", "control/", """
<p>For custom rendezvous: how subscriber incarnations reach a publisher, and how a slot is recovered from an incarnation that is gone.</p>""", [
  E("zd::Rendezvous", "Where new subscriber incarnations come from: an in-process domain, a socket server, or your own. The publisher calls it from its own thread, during <code>collect()</code> and <code>loan()</code>. Implementations own the objects of an incarnation until the publisher lets go of them.", [
    ("pending", "Cheap: asked on every <code>collect()</code>. <code>true</code> when <code>serve()</code> has work."),
    ("serve", "Attaches waiting incarnations (<code>Publisher::attach()</code>) and resets slots proven gone (<code>Publisher::reset()</code>)."),
  ]),
  E("zd::ProofOfDeath", "Proof that a subscriber incarnation can no longer touch its channel. Only with it does <code>Publisher::reset()</code> take back what that incarnation held: taking buffers from a subscriber that is merely slow would change data under it.", [
    ("slot", "The slot."), ("epoch", "The incarnation's epoch."),
    ("from_pidfd", "Verifiable: a proof when the pidfd is readable, which it becomes once its process has exited."),
    ("unverified", "The caller vouches for it, for example after joining the thread that ran the subscriber. A wrong claim harms that subscriber."),
  ]),
 ]),

 ("layout", "Shared-memory layout", "memory/", """
<p>The four objects of a topic and the words in them. You need these only to build your own rendezvous; <code>LocalDomain</code> and <code>TopicServer</code>/<code>TopicClient</code> use them for you.</p>
<table class="compact">
<tr><th>Object</th><th>Written by</th><th>Mapped read-only by</th></tr>
<tr><td><code>PublisherBlock</code></td><td>the publisher</td><td>every subscriber</td></tr>
<tr><td><code>Pool</code></td><td>the publisher</td><td>every subscriber</td></tr>
<tr><td><code>SubscriberBlock</code></td><td>one subscriber incarnation</td><td>the publisher</td></tr>
<tr><td><code>Mailbox</code></td><td colspan="2">the publisher and the subscriber of one channel: the publisher stores an offer into the empty word, either side takes it with an exchange</td></tr>
</table>
<p>No object contains a pointer: descriptors carry offsets into the pool, so every party may map every object at a different address.</p>""", [
  E("zd::Layout", "The shared objects of a topic with Config <code>Cfg</code>, and how to construct and check them.", [
    ("Tr", "<code>Traits&lt;Cfg&gt;</code>."), ("kRing", "<code>Tr::kRing</code>."),
    ("fingerprint", "A hash of everything two parties must agree on: the layout version, every Config value, the cache line, and the size of every object. Stamped into every tag and compared in the process handshake."),
    ("kind_of", "The <code>ObjectKind</code> of an object type."),
    ("construct", "Constructs an object in zeroed, suitably aligned memory of at least <code>sizeof(Object)</code> bytes, and stamps its tag."),
    ("stamp", "Writes a tag."),
    ("check", "<code>true</code> when an object, possibly written by another party, carries the expected tag. Reads the tag once."),
    ("offset_of", "Where buffer <code>id</code> starts in the pool: what a descriptor carries."),
    ("buffer_of", "The buffer a descriptor names, or <code>kNone</code> when it does not name a whole one."),
  ]),
  E("zd::Layout::Tag", "The first bytes of every object: a party checks them before it reads anything else from a mapping.", [
    ("magic", "<code>kMagic</code>"), ("kind", "<code>ObjectKind</code>"), ("version", "<code>kLayoutVersion</code>"),
    ("reserved", "0"), ("fingerprint", "<code>Layout::fingerprint()</code>"), ("bytes", "<code>sizeof</code> the object"),
  ]),
  E("zd::Layout::Header", "The publisher's identity, in its block.", [
    ("state", "<code>BlockState</code>: initialising, ready, closed"),
    ("incarnation", "bumped by every Publisher constructed on the block"),
    ("integrity", "the <code>Integrity</code> the publisher declares"), ("reserved", "0"),
    ("type_id", "what the samples are; 0: untyped"), ("topic", "the topic name, NUL-terminated"),
  ]),
  E("zd::Layout::Channel", "The words of one channel, in the publisher's block. Written by the publisher only.", [
    ("status", "the lifecycle: <code>(epoch &lt;&lt; 32) | ChannelPhase</code>; a subscriber checks both with one load"),
    ("wake", "futex word: bumped to wake the subscriber when it sleeps in <code>wait_for()</code>"),
    ("dropped", "samples not delivered because the grant was full"),
    ("superseded", "latest delivery: offers replaced before they were taken"),
    ("desc", "the descriptor table: offset and length of a buffer, and the gap before its sample"),
    ("avail", "the descriptors the publisher has posted, in order"),
    ("seq", "exact sample numbers, used only behind a <code>kLongGap</code> tag"),
  ]),
  E("zd::Layout::PublisherBlock", "Written by the publisher, mapped read-only by every subscriber.", [
    ("tag", "its tag"), ("header", "the publisher's identity"), ("channel", "one <code>Channel</code> per slot"),
  ]),
  E("zd::Layout::Buffer", "One sample buffer, aligned to <code>kBufferAlign</code>.", [("bytes", "<code>kBufferSize</code> bytes")]),
  E("zd::Layout::Pool", "The sample buffers. Written by the publisher, mapped read-only by every subscriber.", [
    ("tag", "its tag"), ("buffers", "<code>kPool</code> buffers"),
  ]),
  E("zd::Layout::SubscriberBlock", "Written by one subscriber incarnation, mapped read-only by the publisher.", [
    ("tag", "its tag"), ("join_epoch", "0 until it joins; then the epoch it was given"),
    ("leave_epoch", "the epoch it left gracefully; 0 while it has not left"),
    ("delivery", "the <code>Delivery</code> it asks for"), ("wakeups", "1: it may sleep in <code>wait_for()</code>"),
    ("sleeping", "1 while it is about to sleep or sleeps"), ("used", "the descriptors it gives back, in the order it releases them"),
  ]),
  E("zd::Layout::Mailbox", "Shared by the publisher and the subscriber of one channel; latest delivery hands samples over here.", [
    ("tag", "its tag"), ("slot", "0 when empty, else <code>(sample number &lt;&lt; 16) | descriptor</code>"),
  ]),
  E("zd::kMagic", "<code>\"ZDV2\"</code>: the first word of every tag."),
  E("zd::kLayoutVersion", "Bumped whenever the shared layout changes on purpose."),
  E("zd::kLongGap", "<code>0xFFFF</code>: a descriptor tag that means \"read the exact sample number from <code>Channel::seq</code>\". Smaller tags are the number of samples missed right before this one."),
  E("zd::ObjectKind", "Which object a tag belongs to.", values={
    "kPublisherBlock": "a <code>PublisherBlock</code>", "kPool": "a <code>Pool</code>",
    "kSubscriberBlock": "a <code>SubscriberBlock</code>", "kMailbox": "a <code>Mailbox</code>"}),
  E("zd::BlockState", "The publisher's lifecycle as subscribers see it (<code>Header::state</code>).", values={
    "kInitialising": "the constructor runs", "kReady": "everything is set", "kClosed": "the publisher was destroyed"}),
  E("zd::ChannelPhase", "A channel's lifecycle as subscribers see it (<code>Publisher::phase()</code>).", values={
    "kClosed": "no subscriber incarnation attached", "kOpen": "attached; waiting for the subscriber to join",
    "kServing": "joined: samples flow", "kFaulted": "the subscriber broke the protocol and was cut off",
    "kStopped": "the publisher stopped while serving: what it delivered stays valid, nothing new comes"}),
  E("zd::channel_status", "Packs an epoch and a phase into a channel's status word."),
  E("zd::status_epoch", "The epoch of a status word."),
  E("zd::pack_offer", "Packs a descriptor and a sample number into a mailbox word."),
  E("zd::offer_desc", "The descriptor of a mailbox word."),
  E("zd::offer_seq", "The sample number of a mailbox word."),
  E("zd::load_once", "Reads memory another party may be writing exactly once: the compiler may not read it again after the value was checked. Copies whole aligned words."),
 ]),

 ("posix", "POSIX helpers", "posix/memfd.hpp", """
<p>Sealed shared-memory objects for processes. Every object is created by the party that writes it, sealed so that nobody can resize it, and handed to readers through a
separate read-only file description: a mapping made from it can never be turned writable, not even with <code>mprotect()</code>. The objects are not sealed against
writing, though: whoever holds a descriptor can open the object anew through <code>/proc/self/fd</code>, writable (see Limits).</p>""", [
  E("zp::Fd", "Owns a file descriptor. Move-only; closes it when destroyed.", [
    ("Fd", "Empty, or owning <code>fd</code>; or a move, which leaves the source empty."),
    ("operator=", "Move assignment: closes what the target held."), ("~Fd", "Closes the descriptor."),
    ("get", "The descriptor, or -1."), ("operator bool", "<code>true</code> while it owns one."),
    ("release", "Gives up ownership and returns the descriptor."), ("reset", "Closes the current descriptor and owns <code>fd</code>."),
  ]),
  E("zp::Access", "How to map an object.", values={"kReadOnly": "<code>PROT_READ</code>", "kReadWrite": "<code>PROT_READ | PROT_WRITE</code>"}),
  E("zp::create_sealed", "A new memfd of <code>bytes</code> zero bytes, sealed against shrinking, growing and further sealing. An empty <code>Fd</code> on failure."),
  E("zp::reopen_read_only", "The same object through a new, read-only file description: a mapping made from it can never become writable. It does not stop the holder from opening the object anew, writable, through <code>/proc/self/fd</code>."),
  E("zp::Mapping", "A mapped object. Move-only; unmaps it when destroyed.", [
    ("map", "Maps <code>bytes</code> of an object. For objects received from another party it first checks that the object can no longer shrink and is large enough, so the mapping can never fault. An empty Mapping on failure."),
    ("Mapping", "Empty; or a move, which leaves the source empty."), ("operator=", "Move assignment: unmaps what the target held."),
    ("~Mapping", "Unmaps."), ("get", "The first byte."), ("size", "The mapped size."), ("operator bool", "<code>true</code> while it maps something."),
  ]),
 ]),

 ("misuse", "Misuse handling", "common/misuse.hpp", """
<p>API misuse never corrupts state: the offending call is refused either way. The policy decides whether the program also stops.</p>""", [
  E("zd::OnMisuse", "What happens when the application breaks an API rule.", values={
    "kTrap": "print the misuse to stderr and abort: the default without <code>NDEBUG</code>",
    "kCount": "refuse the call and count it: the default with <code>NDEBUG</code>"}),
  E("zd::kDefaultOnMisuse", "<code>kTrap</code> in debug builds, <code>kCount</code> in release builds."),
  E("zd::Misuse", "The API rules the library enforces.", values={
    "kNotALoan": "<code>publish()</code> of an empty or moved-from loan", "kForeignLoan": "a loan of another publisher",
    "kInvalidSize": "<code>publish()</code> with size 0 or more than the buffer",
    "kWorkingExceeded": "<code>loan()</code> while <code>kWorking</code> loans are already out",
    "kZeroCopyForbidden": "<code>take()</code> where only checked copies are allowed",
    "kCount_": "the number of kinds, not a misuse"}),
  E("zd::to_string", "A short English description of a <code>Misuse</code>.", match="Misuse", title="to_string(Misuse)"),
  E("zd::MisuseLog", "Counts misuse per kind and applies the policy. Every Publisher and Subscriber has one (<code>misuse()</code>).", [
    ("MisuseLog", "A log with this policy."),
    ("report", "Counts <code>m</code>; with <code>kTrap</code> prints it and aborts. Returns <code>false</code>."),
    ("total", "Misuses so far."), ("count", "Misuses of one kind so far."), ("policy", "The policy."),
  ]),
 ]),

 ("basics", "Basics", "core/types.hpp, common/", """
<p>Small shared vocabulary.</p>""", [
  E("zc::kCacheLine", "The cache line size the layout assumes: <code>ZC_CACHE_LINE</code>, 64 unless defined before the first include. Every shared word that two parties use sits on its own line. Both sides of a topic must agree; the layout fingerprint includes it."),
  E("zc::kNone", "<code>0xFFFF</code>: no buffer or descriptor."),
  E("zc::Mask", "A set of slots: bit <i>c</i> is slot <i>c</i>. Addresses of <code>publish()</code>, <code>Publisher::serving()</code>."),
  E("zc::bit", "The mask of slot <code>participant</code> alone."),
  E("zc::is_pow2", "<code>true</code> for a power of two."),
  E("zd::kPageSize", "4096: the page size sealed buffers are aligned to."),
  E("zd::fnv1a64", "64-bit FNV-1a over a string, at compile time: type ids and layout fingerprints."),
  E("zd::fnv1a64_mix", "Mixes the 8 bytes of a value into an FNV-1a hash."),
 ]),
]

# Public headers: everything they declare at public scope is API, except these internal classes.
PUBLIC_HEADERS = """
core/types.hpp direct/common/basics.hpp direct/common/hash.hpp direct/common/misuse.hpp
direct/communication/channel_tx.hpp direct/communication/publisher.hpp direct/communication/subscriber.hpp
direct/config/config.hpp direct/config/topic_name.hpp direct/config/traits.hpp
direct/control/proof_of_death.hpp direct/control/rendezvous.hpp direct/control/subscriber_state.hpp
direct/memory/checked_load.hpp direct/memory/layout.hpp direct/memory/words.hpp
direct/posix/memfd.hpp direct/rendezvous/handshake.hpp direct/rendezvous/local_domain.hpp
direct/rendezvous/topic_client.hpp direct/rendezvous/topic_server.hpp
idl/plain.hpp idl/columns.hpp idl/crc32c.hpp idl/io.hpp
""".split()
INTERNAL_CLASSES = {"zc::direct::ChannelTx"}

# Headers that only the library uses; listed in the reference so that readers know what they are.
INTERNAL_HEADERS = [
 ("direct/communication/tx_ring.hpp", "TxRing: the publisher's half of a channel's split ring"),
 ("direct/communication/rx_ring.hpp", "RxRing: the subscriber's half, which checks everything it reads"),
 ("direct/communication/buffer_ledger.hpp", "BufferLedger: whether each buffer is free, loaned or held"),
 ("direct/communication/channel_tx.hpp", "ChannelTx: one channel's delivery (ChannelStats there is public)"),
 ("direct/communication/wake_protocol.hpp", "WakeProtocol: the futex sleep and wake halves of wait_for()"),
 ("direct/control/membership.hpp", "Membership: slot phases, epochs and status words, publisher side"),
 ("direct/control/subscription.hpp", "Subscription: meet, join, refresh and leave, subscriber side"),
 ("direct/common/intrusive_list.hpp", "IntrusiveList: the live Samples of a subscriber"),
 ("direct/posix/futex.hpp", "futex wait and wake"),
 ("direct/posix/pages.hpp", "PageMemory and mprotect for sealed publishing"),
 ("direct/posix/unix_socket.hpp", "abstract socket names, descriptor passing, the peer's pidfd"),
 ("core/index_ring.hpp", "IndexRing: the FIFO of free buffers"),
 ("core/split_ring_layout.hpp", "the split-ring wire structs (Desc, Avail, Used)"),
]
