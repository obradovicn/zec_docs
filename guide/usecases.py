"""What index.html says about the use cases, and the snippets and diagrams the other sections use.

The use cases themselves are in uc_delivery.py, uc_typed.py and uc_isolation.py; their shape is
described in gen.py (render_usecases) and diagrams.py.
"""
from diagrams import arrow, block, group, lit
import uc_delivery
import uc_isolation
import uc_typed

USECASES = uc_delivery.USECASES + uc_typed.USECASES + uc_isolation.USECASES

D = "include/zc/direct/"
P_PUB, P_SUB = D + "communication/publisher.hpp", D + "communication/subscriber.hpp"
P_CH, P_WAKE = D + "communication/channel_tx.hpp", D + "communication/wake_protocol.hpp"
P_LEDGER, P_RX, P_TX = D + "communication/buffer_ledger.hpp", D + "communication/rx_ring.hpp", D + "communication/tx_ring.hpp"
P_MEMB, P_SUBS, P_POD = D + "control/membership.hpp", D + "control/subscription.hpp", D + "control/proof_of_death.hpp"
P_RDV, P_STATE = D + "control/rendezvous.hpp", D + "control/subscriber_state.hpp"
P_DOM, P_SRV, P_CLI = D + "rendezvous/local_domain.hpp", D + "rendezvous/topic_server.hpp", D + "rendezvous/topic_client.hpp"
P_HS, P_TYPED, P_ARENA = D + "rendezvous/handshake.hpp", D + "typed/typed.hpp", D + "memory/arena.hpp"
P_LAYOUT, P_WORDS, P_TRAITS = D + "memory/layout.hpp", D + "memory/words.hpp", D + "config/traits.hpp"
P_MEMFD, P_UNIX, P_PAGES, P_FUTEX = D + "posix/memfd.hpp", D + "posix/unix_socket.hpp", D + "posix/pages.hpp", D + "posix/futex.hpp"
P_MISUSE = D + "common/misuse.hpp"


def fn(path, start, title, comments=True, **more):
    """A function or class: from its comment to its closing brace."""
    return dict(path=path, start=lit(start), block=True, comments=comments, title=title, **more)


LIB_SNIPPETS = {
    # publisher
    "publisher.ctor": dict(path=P_PUB, start=lit("Publisher(const Wiring &w"), end=lit("membership_(w.block) {"),
                           block=True, title="Publisher::Publisher"),
    "publisher.dtor": fn(P_PUB, "~Publisher() {", "Publisher::~Publisher"),
    "publisher.loan": fn(P_PUB, "[[nodiscard]] Loan loan() {", "Publisher::loan"),
    "publisher.publish": fn(P_PUB, "PublishResult publish(Loan &&loan, std::uint32_t size", "Publisher::publish"),
    "publisher.collect": fn(P_PUB, "void collect() {", "Publisher::collect"),
    "publisher.attach": fn(P_PUB, "std::uint32_t attach(unsigned slot", "Publisher::attach"),
    "publisher.reset": fn(P_PUB, "bool reset(const ProofOfDeath &proof) {", "Publisher::reset"),
    "publisher.tend": fn(P_PUB, "void tend(unsigned batch) {", "Publisher::tend (private)"),
    "publisher.close": fn(P_PUB, "ZC_COLD void close(unsigned c, ChannelPhase phase) {", "Publisher::close (private)"),
    "publisher.wake": fn(P_PUB, "void wake(Mask delivered) {", "Publisher::wake (private)"),
    # channel, ledger, rings
    "channel.deliver": fn(P_CH, "Outcome deliver(Ledger &ledger", "ChannelTx::deliver"),
    "channel.collect_returns": fn(P_CH, "bool collect_returns(Ledger &ledger) {", "ChannelTx::collect_returns"),
    "channel.room": fn(P_CH, "Room room(Ledger &ledger) {", "ChannelTx::room"),
    "channel.offer_latest": fn(P_CH, "Outcome offer_latest(", "ChannelTx::offer_latest"),
    "channel.withdraw_offer": fn(P_CH, "bool withdraw_offer(Ledger &ledger) {", "ChannelTx::withdraw_offer"),
    "channel.release": fn(P_CH, "void release(Ledger &ledger) {", "ChannelTx::release"),
    "ledger.lend": fn(P_LEDGER, "bool lend(std::uint16_t &id, std::uint32_t &generation) {", "BufferLedger::lend"),
    "ledger.is_lent": fn(P_LEDGER, "bool is_lent(std::uint16_t id, std::uint32_t generation) const {", "BufferLedger::is_lent"),
    "ledger.hold": fn(P_LEDGER, "void hold(std::uint16_t id, Mask holders) {", "BufferLedger::hold"),
    "ledger.drop_holder": fn(P_LEDGER, "void drop_holder(std::uint16_t id, unsigned channel) {", "BufferLedger::drop_holder"),
    "ledger.drop_channel": fn(P_LEDGER, "void drop_channel(unsigned channel, unsigned &held) {", "BufferLedger::drop_channel"),
    "rx.take": fn(P_RX, "bool take(Taken &out) noexcept {", "RxRing::take"),
    "rx.accept": fn(P_RX, "bool accept(std::uint16_t id, Taken &out) noexcept {", "RxRing::accept"),
    "rx.give_back": fn(P_RX, "bool give_back(std::uint16_t id, std::uint32_t len) noexcept {", "RxRing::give_back"),
    "tx.reap": fn(P_TX, "template <class F> Reap reap(F &&returned) noexcept {", "TxRing::reap"),
    "tx.revoke": fn(P_TX, "std::uint32_t revoke(std::uint16_t id) noexcept {", "TxRing::revoke"),
    # subscriber
    "subscriber.ctor": dict(path=P_SUB, start=lit("Subscriber(const Wiring &w, const Options &o"),
                            end=lit("subscription_(terms(w, o)) {"), block=True, title="Subscriber::Subscriber"),
    "subscriber.dtor": fn(P_SUB, "~Subscriber() {", "Subscriber::~Subscriber", comments=False),
    "subscriber.take": fn(P_SUB, "std::optional<Sample> take() {", "Subscriber::take"),
    "subscriber.take_copy": fn(P_SUB, "std::optional<CopyInfo> take_copy(", "Subscriber::take_copy"),
    "subscriber.wait_for": fn(P_SUB, "bool wait_for(std::chrono::nanoseconds timeout) {", "Subscriber::wait_for"),
    "subscriber.leave": fn(P_SUB, "void leave() {", "Subscriber::leave"),
    "subscriber.refresh": fn(P_SUB, "SubscriberState refresh() {", "Subscriber::refresh"),
    "subscriber.take_raw": fn(P_SUB, "ZC_HOT_INLINE bool take_raw(Raw &out) {", "Subscriber::take_raw (private)", comments=False),
    "subscriber.release": fn(P_SUB, "void release(Sample &s) {", "Subscriber::release (private)", comments=False),
    "wake.protocol": dict(path=P_WAKE, start=lit("// The sleep and wake halves"), end=lit("// the wait changes the word"),
                          title="WakeProtocol: why no wake is lost"),
    "wake.sleep": dict(path=P_WAKE, start=lit("// Subscriber side. Sleeps"), end=lit("static void sleep("), block=True,
                       title="WakeProtocol::sleep"),
    "wake.wake": dict(path=P_WAKE, start=lit("// Publisher side. Wakes"), end=lit("static void wake("), block=True,
                      title="WakeProtocol::wake"),
    "futex.wait": fn(P_FUTEX, "inline void futex_wait(", "futex_wait"),
    "futex.wake": fn(P_FUTEX, "inline void futex_wake_all(", "futex_wake_all"),
    # control
    "membership.restart": fn(P_MEMB, "void restart() {", "Membership::restart"),
    "membership.stop_all": fn(P_MEMB, "void stop_all() {", "Membership::stop_all"),
    "membership.open": fn(P_MEMB, "std::uint32_t open(unsigned slot, const SubscriberBlock *sub) {", "Membership::open"),
    "membership.admit": fn(P_MEMB, "ZC_COLD Admission admit(unsigned slot, Delivery &delivery) {", "Membership::admit"),
    "membership.close": fn(P_MEMB, "ZC_COLD void close(unsigned slot, ChannelPhase phase) {", "Membership::close"),
    "subscription.start": fn(P_SUBS, "void start(Delivery delivery, bool wakeups) {", "Subscription::start"),
    "subscription.meet": fn(P_SUBS, "bool meet_publisher() {", "Subscription::meet_publisher"),
    "subscription.join": fn(P_SUBS, "void join() {", "Subscription::join", comments=False),
    "subscription.refresh": fn(P_SUBS, "template <class Waiting> SubscriberState refresh(", "Subscription::refresh"),
    "subscription.leave": fn(P_SUBS, "void announce_leave() {", "Subscription::announce_leave", comments=False),
    "pod.from_pidfd": fn(P_POD, "static std::optional<ProofOfDeath> from_pidfd(", "ProofOfDeath::from_pidfd"),
    "pod.unverified": fn(P_POD, "static ProofOfDeath unverified(", "ProofOfDeath::unverified"),
    "rendezvous.iface": dict(path=P_RDV, whole=True, title="control/rendezvous.hpp"),
    "states.enums": dict(path=P_STATE, start=lit("enum class SubscriberState : std::uint8_t {"),
                         end=lit("enum class Refusal : std::uint8_t {"), block=True, title="SubscriberState and Refusal"),
    "words.phase": fn(P_WORDS, "enum class ChannelPhase : std::uint32_t {", "ChannelPhase", comments=False),
    # rendezvous
    "domain.subscribe": fn(P_DOM, "SubscriberT subscribe(unsigned slot", "LocalDomain::subscribe(slot)"),
    "domain.subscribe_any": fn(P_DOM, "SubscriberT subscribe(typename SubscriberT::Options options",
                               "LocalDomain::subscribe(options)"),
    "domain.incarnation": fn(P_DOM, "SubscriberT incarnation(unsigned slot, bool claimed",
                             "LocalDomain::incarnation (private)"),
    "domain.serve": fn(P_DOM, "void serve(PublisherT &pub) override {", "LocalDomain::serve", comments=False),
    "domain.closed": fn(P_DOM, "static void closed(void *context) {", "LocalDomain::closed (private)", comments=False),
    "server.ctor": dict(path=P_SRV, start=lit("explicit TopicServer(std::string topic"),
                        end=lit(": topic_(std::move(topic)), opts_(o) {"), block=True, title="TopicServer::TopicServer"),
    "server.pending": fn(P_SRV, "bool pending() const override {", "TopicServer::pending", comments=False),
    "server.serve": fn(P_SRV, "void serve(PublisherT &pub) override {", "TopicServer::serve", comments=False),
    "server.watch": fn(P_SRV, "void watch(PublisherT &pub) {", "TopicServer::watch (private)"),
    "server.welcome": fn(P_SRV, "bool welcome(PublisherT &pub, Waiting &w) {", "TopicServer::welcome (private)"),
    "server.pick_slot": fn(P_SRV, "unsigned pick_slot(const PublisherT &pub, std::uint32_t wanted) const {",
                           "TopicServer::pick_slot (private)", comments=False),
    "client.connect": fn(P_CLI, "Handshake connect(const Options &o) {", "TopicClient::connect (private)", comments=False),
    "client.alive": fn(P_CLI, "bool publisher_alive() const {", "TopicClient::publisher_alive"),
    "handshake.messages": dict(path=P_HS, start=lit("struct Hello {"), end=lit("struct Welcome {"), block=True,
                               title="Hello and Welcome"),
    "memfd.create_sealed": fn(P_MEMFD, "inline Fd create_sealed(", "create_sealed"),
    "memfd.reopen_read_only": fn(P_MEMFD, "inline Fd reopen_read_only(", "reopen_read_only"),
    "memfd.map": fn(P_MEMFD, "static Mapping map(const Fd &fd, std::size_t bytes, Access access) {", "Mapping::map",
                    comments=False),
    "unix.peer_pidfd": fn(P_UNIX, "inline Fd peer_pidfd(int sock, pid_t pid) {", "peer_pidfd"),
    "pages.protect": fn(P_PAGES, "inline bool protect(void *p, std::size_t bytes, bool writable) {", "protect"),
    # typed, memory, config
    "typed.topic": fn(P_TYPED, "template <class Topic> struct TypedTopic {", "TypedTopic"),
    "typed.loan": fn(P_TYPED, "explicit Loan(typename Raw::Loan raw)", "TypedPublisher::Loan::Loan (private)", comments=False),
    "typed.publish": fn(P_TYPED, "PublishResult publish(Loan &&loan, Mask to = Raw::kEveryone) {", "TypedPublisher::publish"),
    "typed.take": fn(P_TYPED, "std::optional<Sample> take() {", "TypedSubscriber::take"),
    "typed.take_snapshot": fn(P_TYPED, "bool take_snapshot(Snapshot &into) {", "TypedSubscriber::take_snapshot"),
    "typed.snapshot": fn(P_TYPED, "struct Snapshot {", "TypedSubscriber::Snapshot"),
    "arena.seq": dict(path=P_ARENA, start=lit("// A field of a sample: `count` elements of T"), end=lit("using Str = Seq<char>;"),
                      title="Seq and Str"),
    "arena.allocate": fn(P_ARENA, "template <class T> T *allocate(Seq<T> &field, std::size_t count) {", "Arena::allocate"),
    "arena.view": dict(path=P_ARENA, start=lit("// The elements of `field`, or nullopt"), end=lit("view(const Seq<T> &field,"),
                       block=True, title="SampleView::view"),
    "layout.objects": dict(path=P_LAYOUT, start=lit("// The shared-memory objects of one direct topic."),
                           end=lit("// every party may map every object at a different address."), title="memory/layout.hpp"),
    "layout.channel": fn(P_LAYOUT, "struct Channel {", "Layout::Channel", comments=False),
    "layout.subscriber_block": fn(P_LAYOUT, "struct SubscriberBlock {", "Layout::SubscriberBlock", comments=False),
    "layout.construct": fn(P_LAYOUT, "template <class Object> static Object *construct(void *memory) {", "Layout::construct"),
    "layout.check": fn(P_LAYOUT, "template <class Object> static bool check(const Object &object) {", "Layout::check"),
    "layout.buffer_of": fn(P_LAYOUT, "static constexpr std::uint32_t buffer_of(", "Layout::buffer_of"),
    "traits.isolation": dict(path=P_TRAITS, start=lit("// Pool size at which no subscriber can cost another one"),
                             end=lit("static constexpr bool kIsolated"), title="Traits: the isolation minimum"),
    "traits.reap": dict(path=P_TRAITS, start=lit("// The publisher takes a channel's returns back once it holds"),
                        end=lit("static constexpr unsigned kReapBatch"), title="Traits::kReapBatch"),
    "traits.overcommit": dict(path=P_TRAITS, start=lit("static_assert(kIsolated ||"),
                              end=lit("set kOvercommit = true to accept that."), title="Traits: overcommit is refused"),
    "misuse.enums": dict(path=P_MISUSE, start=lit("enum class OnMisuse : std::uint8_t {"),
                         end=lit("enum class Misuse : std::uint8_t {"), block=True, title="OnMisuse and Misuse"),
}

DOC_SNIPPETS = {
    "doc:config": dict(path=D + "config/config.hpp", start=lit("// Config contract"),
                       end=lit("// The rules the contract must satisfy"), title="the Config contract"),
    "doc:zidl": dict(path="idl/demo.zidl", whole=True, title="idl/demo.zidl"),
    "doc:zidl.lang": dict(path="tools/zidl/zidl.py", start=lit("package demo.sensors;"),
                          end=lit("bool (use u8) and enums are checked by the generated validate()."),
                          title="the zidl language (tools/zidl/zidl.py)"),
    "doc:zidl.struct": dict(path="idl/demo.zidl.hpp", start=lit("struct WheelSpeed {"),
                            end=lit("static_assert(offsetof(WheelSpeed, counter) == 28);"), title="generated: WheelSpeed"),
    "doc:zidl.validate": dict(path="idl/demo.zidl.hpp", start=lit("inline bool validate(const PointCloud &v"), block=True,
                              title="generated: validate(PointCloud)"),
    "doc:zidl.topic": dict(path="idl/demo.zidl.hpp", start=lit("struct WheelSpeedTopic {"), block=True,
                           title="generated: WheelSpeedTopic"),
    "doc:cmake.options": dict(path="CMakeLists.txt", start=lit('set(ZC_SANITIZE "none"'), end=lit("option(ZC_BUILD_BENCH"),
                              title="CMakeLists.txt: options"),
    "doc:cmake.mvps": dict(path="CMakeLists.txt", start=lit("set(ZC_MVPS"), end=lit("endforeach()"),
                           title="CMakeLists.txt: one target and one test per use case"),
}

# ------------------------------------------------------------------ diagrams outside the use cases

EXTRA_DIAGRAMS = {
    "overview": {
        "w": 940, "h": 470,
        "groups": [
            group("pp", "publisher process", 300, 4, 340, 116, "process",
                  "The process that publishes. Everything it needs to decide who holds which buffer stays in its "
                  "private memory."),
            group("shm", "shared memory of one topic", 4, 136, 932, 186, "memory",
                  "The topic's objects. Colour says who writes: blue the publisher, green one subscriber, amber both "
                  "sides of one channel. Everybody may read what concerns them; nobody writes what another party "
                  "trusts without checking.", ["lib:layout.objects"]),
            group("sa", "subscriber process A", 4, 340, 300, 126, "process", "A subscriber in its own process.",
                  lb=True),
            group("sb", "subscriber process B", 636, 340, 300, 126, "process", "Another subscriber, isolated from A.",
                  lb=True),
        ],
        "blocks": [
            block("pub", "Publisher", 320, 34, 300, 70, "lib",
                  "Owns the pool. Its bookkeeping (free list, loans, which subscriber holds which buffer, the phase of "
                  "every slot) is private: a subscriber cannot corrupt it, only lie in its own block, and every "
                  "such lie is checked.", ["api:zd::Publisher"], sub="private bookkeeping"),
            block("sblockA", "SubscriberBlock A", 20, 162, 150, 144, "submem",
                  "Written by subscriber A only: its join and leave epochs, options and used ring.",
                  ["api:zd::Layout::SubscriberBlock"], sub="returns · epochs"),
            block("mailA", "Mailbox A", 180, 162, 110, 144, "mail",
                  "The latest-delivery offer word of A's channel, the only word both sides write. A wrong value "
                  "written here cuts off channel A only.", ["api:zd::Layout::Mailbox"], sub="offer word"),
            block("pool", "Pool", 320, 162, 145, 144, "pubmem",
                  "The sample buffers. Written by the publisher's application, read in place by subscribers through "
                  "read-only mappings.", ["api:zd::Layout::Pool"], sub="sample buffers"),
            block("pblock", "PublisherBlock", 475, 162, 145, 144, "pubmem",
                  "Header and one channel per slot: status, wake word, loss counters, descriptors.",
                  ["api:zd::Layout::Channel"], sub="header · channels"),
            block("mailB", "Mailbox B", 650, 162, 110, 144, "mail", "The offer word of B's channel.",
                  ["api:zd::Layout::Mailbox"], sub="offer word"),
            block("sblockB", "SubscriberBlock B", 770, 162, 150, 144, "submem", "Written by subscriber B only.",
                  ["api:zd::Layout::SubscriberBlock"], sub="returns · epochs"),
            block("subA", "Subscriber A", 20, 368, 268, 80, "lib",
                  "Reads samples in place. Its mappings of the pool and of the publisher's block are read-only, so a "
                  "fault in A cannot change what B reads.", ["api:zd::Subscriber"], sub="read-only mappings"),
            block("subB", "Subscriber B", 652, 368, 268, 80, "lib", "Like A, in its own slot.", ["api:zd::Subscriber"],
                  sub="read-only mappings"),
        ],
        "arrows": [
            arrow("o_pool", "pub", "pool", "write", "samples", "Through loans, the application writes samples into "
                  "the pool.", ["lib:publisher.loan"], fs="b", fp=0.2, ts="t"),
            arrow("o_pblock", "pub", "pblock", "write", "descriptors", "Descriptors, status words, wake words.",
                  ["lib:channel.deliver"], fs="b", fp=0.8, ts="t"),
            arrow("o_mailA", "pub", "mailA", "write", "offer", "Latest delivery: the newest sample is offered here.",
                  ["lib:channel.offer_latest"], fs="l", fp=0.6, ts="t"),
            arrow("o_mailB", "pub", "mailB", "write", "offer", "Latest delivery for B.", ["lib:channel.offer_latest"],
                  fs="r", fp=0.6, ts="t"),
            arrow("o_retA", "subA", "sblockA", "write", "returns", "A gives buffers back through its used ring.",
                  ["lib:subscriber.release"], fs="t", fp=0.25, ts="b"),
            arrow("o_takeA", "subA", "mailA", "write", "take", "A takes an offer by exchanging the word with 0.",
                  ["lib:subscriber.take_raw"], fs="t", fp=0.8, ts="b"),
            arrow("o_takeB", "subB", "mailB", "write", "take", "B takes an offer.", ["lib:subscriber.take_raw"],
                  fs="t", fp=0.2, ts="b"),
            arrow("o_retB", "subB", "sblockB", "write", "returns", "B gives buffers back.", ["lib:subscriber.release"],
                  fs="t", fp=0.75, ts="b"),
            arrow("o_readA", "pool", "subA", "read", "reads in place", "Zero copy: A reads the publisher's buffer.",
                  ["lib:subscriber.take"], fs="b", fp=0.3, ts="r", tp=0.4),
            arrow("o_readB", "pool", "subB", "read", "reads in place", "B reads the same buffer.",
                  ["lib:subscriber.take"], fs="b", fp=0.8, ts="l", tp=0.4),
        ],
    },
    "states": {
        "w": 940, "h": 330,
        "groups": [],
        "blocks": [
            block("st_new", "constructed", 170, 26, 160, 50, "app",
                  "<code>Subscriber</code> constructed: the constructor checks the wiring and every object's tag, then "
                  "announces its options in its own block.", ["lib:subscriber.ctor"]),
            block("st_joining", "kJoining", 170, 136, 160, 56, "state",
                  "Waiting until the publisher exists, is of the expected type, and has attached this incarnation; "
                  "then it quotes the epoch.", ["lib:subscription.refresh"]),
            block("st_refused", "kRefused", 170, 250, 160, 50, "final",
                  "Could not join: see <code>refusal()</code>. Final.", ["lib:states.enums"]),
            block("st_serving", "kServing", 440, 136, 160, 56, "state",
                  "Samples flow. While all is well, <code>refresh()</code> costs one load of the channel's status word.",
                  ["lib:subscription.refresh"]),
            block("st_left", "kLeft", 690, 14, 180, 48, "final", "Left gracefully. Final.",
                  ["lib:subscription.leave"]),
            block("st_revoked", "kRevoked", 690, 84, 180, 48, "final",
                  "The publisher closed or cut off this incarnation. Final.", ["lib:membership.close"]),
            block("st_gone", "kPublisherGone", 690, 154, 180, 48, "final",
                  "The publisher stopped and everything it delivered was taken, or it restarted. Final.",
                  ["lib:membership.stop_all"]),
            block("st_broken", "kBroken", 690, 224, 180, 48, "final",
                  "The publisher posted something impossible. Final.", ["lib:subscriber.take_raw"]),
        ],
        "arrows": [
            arrow("t_start", "st_new", "st_joining", "flow", "start()",
                  "Writes delivery and wakeups into its own block; joins at once if the publisher is there.",
                  ["lib:subscription.start"]),
            arrow("t_bad", "st_new", "st_refused", "flow", "bad objects · slot busy",
                  "A mapping is missing or untagged, or (in a LocalDomain) another Subscriber holds the slot asked "
                  "for, or every slot.",
                  ["lib:subscriber.ctor"], fs="l", ts="l", bend=-40),
            arrow("t_type", "st_joining", "st_refused", "flow", "other type",
                  "The publisher publishes another type: <code>Refusal::kTypeMismatch</code>.", ["lib:subscription.meet"]),
            arrow("t_admit", "st_joining", "st_serving", "flow", "admitted",
                  "The publisher's <code>collect()</code> read the quoted epoch and set the status word to serving.",
                  ["lib:membership.admit", "lib:subscription.refresh"]),
            arrow("t_left", "st_serving", "st_left", "flow", "leave()",
                  "Deferred until every sample is released, so that no sample changes while it is read.",
                  ["lib:subscriber.leave"]),
            arrow("t_revoked", "st_serving", "st_revoked", "flow", "closed · reset",
                  "The status word names another phase or epoch: the slot was reset or the channel faulted.",
                  ["lib:subscription.refresh"]),
            arrow("t_gone", "st_serving", "st_gone", "flow", "publisher gone",
                  "Header closed or incarnation changed; with <code>kStopped</code> only after the subscriber has "
                  "taken what was delivered.", ["lib:subscription.refresh"]),
            arrow("t_broken", "st_serving", "st_broken", "flow", "bad ring",
                  "The ring is unusable, for example a flooded avail index.", ["lib:rx.take"]),
        ],
    },
    "phases": {
        "w": 940, "h": 300,
        "groups": [],
        "blocks": [
            block("ph_closed", "kClosed", 40, 120, 150, 56, "state",
                  "No incarnation attached; the slot is free.", ["lib:words.phase"]),
            block("ph_open", "kOpen", 290, 120, 150, 56, "state",
                  "Attached; waiting for the subscriber to quote the epoch.", ["lib:membership.open"]),
            block("ph_serving", "kServing", 540, 120, 150, 56, "state",
                  "Joined: <code>publish()</code> delivers to this slot.", ["lib:membership.admit"]),
            block("ph_stopped", "kStopped", 780, 120, 140, 56, "final",
                  "The publisher stopped while serving; what it delivered stays with the subscriber.",
                  ["lib:membership.stop_all"]),
            block("ph_faulted", "kFaulted", 540, 230, 150, 56, "state",
                  "The subscriber broke the protocol and was cut off; the slot is free again.",
                  ["lib:publisher.close"]),
        ],
        "arrows": [
            arrow("p_attach", "ph_closed", "ph_open", "flow", "attach()",
                  "A rendezvous attaches a new incarnation: the epoch goes up by one.",
                  ["lib:publisher.attach", "lib:membership.open"]),
            arrow("p_admit", "ph_open", "ph_serving", "flow", "join epoch quoted",
                  "<code>collect()</code> sees the epoch in the subscriber's block.", ["lib:membership.admit"]),
            arrow("p_close", "ph_serving", "ph_closed", "flow", "leave · reset(proof)",
                  "It left, or a proof of death for this epoch arrived: everything it held comes back.",
                  ["lib:publisher.reset", "lib:channel.release"], fs="t", ts="t", bend=-60),
            arrow("p_never", "ph_open", "ph_closed", "flow", "reset before join",
                  "The subscriber died before it joined.", ["lib:domain.serve"], fs="b", ts="b", bend=40),
            arrow("p_fault", "ph_serving", "ph_faulted", "flow", "protocol broken",
                  "A forged return or a corrupt mailbox: this channel only is closed.",
                  ["lib:channel.collect_returns", "lib:channel.withdraw_offer"]),
            arrow("p_reopen", "ph_faulted", "ph_open", "flow", "attach() again",
                  "A faulted slot is free for the next incarnation.", ["lib:publisher.attach"], fs="l", ts="b"),
            arrow("p_stop", "ph_serving", "ph_stopped", "flow", "~Publisher()",
                  "Serving slots are stopped, all others closed.", ["lib:publisher.dtor"]),
        ],
    },
    "buffer": {
        "w": 940, "h": 270,
        "groups": [],
        "blocks": [
            block("bf_free", "free", 60, 100, 170, 60, "state",
                  "In the ledger's FIFO free list.", ["lib:ledger.lend"]),
            block("bf_lent", "lent", 385, 100, 170, 60, "state",
                  "Out on a loan, with a new generation: only the application writes it. A stale or foreign loan is "
                  "refused by <code>publish()</code>.", ["lib:ledger.lend", "lib:ledger.is_lent"]),
            block("bf_held", "held", 710, 100, 170, 60, "state",
                  "Published: the holders mask says which channels may still read it. Nobody writes it.",
                  ["lib:ledger.hold"]),
        ],
        "arrows": [
            arrow("b_loan", "bf_free", "bf_lent", "flow", "loan()", "At most <code>kWorking</code> loans at once.",
                  ["lib:publisher.loan"]),
            arrow("b_cancel", "bf_lent", "bf_free", "flow", "cancel() · dropped · nobody",
                  "The loan was cancelled or destroyed, or published to nobody.", ["lib:ledger.hold"],
                  fs="b", ts="b", bend=50),
            arrow("b_publish", "bf_lent", "bf_held", "flow", "publish()",
                  "Holders = the channels it was delivered to.", ["lib:publisher.publish"]),
            arrow("b_back", "bf_held", "bf_free", "flow", "last holder gave it back",
                  "Returned through the used rings, or taken back when a channel closed.",
                  ["lib:ledger.drop_holder", "lib:ledger.drop_channel"], fs="t", ts="t", bend=-60),
        ],
    },
}

INTRO = """
<p>Each use case below has the same parts. <b>When</b> and <b>Guarantees</b> say what it is for and what you can rely
on. The <b>block diagram</b> shows who runs where and which memory each party writes; the <b>sequence</b> shows one run
of the program, step by step. Click any block, arrow or step: the panel under the diagrams explains it and shows the
code behind it, cut from the sources, with a link to the lines. The <b>MVP</b> is a complete program in
<code>examples/mvp/</code>; CMake builds it and <code>ctest</code> runs it, so every program shown here compiles and
passes. <b>Proven by</b> lists the tests that check the guarantees; click one to read it.</p>
<div class="legend-static">
  <span class="lg k-app">application</span><span class="lg k-lib">library object</span>
  <span class="lg k-pubmem">written by the publisher</span><span class="lg k-submem">written by one subscriber</span>
  <span class="lg k-mail">written by both</span><span class="lg k-kernel">kernel</span><span class="lg k-private">private memory</span>
  <span class="la a-call">call</span><span class="la a-write">writes</span><span class="la a-read">reads</span>
  <span class="la a-signal">socket, futex, signal</span>
</div>
"""

G = "docs/guide/"
FILES = [
    ("Library: include/zc/direct/ (a unit includes only units above it)", [
        (D + "direct.hpp", "the umbrella header: threads and typed topics"),
        (D + "common/basics.hpp", "attributes (<code>ZC_COLD</code>, <code>ZC_HOT_INLINE</code>), the page size"),
        (D + "common/hash.hpp", "FNV-1a, for layout fingerprints"),
        (D + "common/misuse.hpp", "the misuse policy: trap or count"),
        (D + "common/intrusive_list.hpp", "the list of a subscriber's live samples"),
        (D + "posix/memfd.hpp", "sealed memfds, read-only reopening, checked mappings"),
        (D + "posix/futex.hpp", "futex wait and wake"),
        (D + "posix/pages.hpp", "page-aligned memory, <code>mprotect</code>"),
        (D + "posix/unix_socket.hpp", "abstract socket names, file descriptor passing, pidfds"),
        (D + "config/config.hpp", "the Config contract, <code>Delivery</code>, <code>Integrity</code>"),
        (D + "config/traits.hpp", "defaults and compile-time rules"),
        (D + "config/topic_name.hpp", "topic naming rules"),
        (D + "memory/layout.hpp", "the four shared objects, their tags, fingerprint"),
        (D + "memory/words.hpp", "status and offer words, object kinds, phases"),
        (D + "memory/checked_load.hpp", "<code>load_once</code>: one read of shared memory"),
        (D + "memory/arena.hpp", "<code>Seq</code>, <code>Str</code>, <code>Span</code>, <code>SampleView</code>, <code>Arena</code>"),
        (D + "control/membership.hpp", "the publisher's view of its slots"),
        (D + "control/subscription.hpp", "the subscriber's side of the join protocol"),
        (D + "control/subscriber_state.hpp", "<code>SubscriberState</code>, <code>Refusal</code>"),
        (D + "control/rendezvous.hpp", "the interface a rendezvous implements"),
        (D + "control/proof_of_death.hpp", "what <code>Publisher::reset()</code> requires"),
        (D + "communication/publisher.hpp", "<code>Publisher</code>, <code>Loan</code>, <code>PublishResult</code>"),
        (D + "communication/subscriber.hpp", "<code>Subscriber</code>, <code>Sample</code>"),
        (D + "communication/channel_tx.hpp", "the publisher's side of one channel"),
        (D + "communication/buffer_ledger.hpp", "free list, loans and holders of the pool"),
        (D + "communication/tx_ring.hpp", "publisher half of the split ring"),
        (D + "communication/rx_ring.hpp", "subscriber half of the split ring, with its checks"),
        (D + "communication/wake_protocol.hpp", "sleep and wake for <code>wait_for()</code>"),
        (D + "rendezvous/local_domain.hpp", "threads of one process"),
        (D + "rendezvous/topic_server.hpp", "processes: the publisher's side"),
        (D + "rendezvous/topic_client.hpp", "processes: the subscriber's side"),
        (D + "rendezvous/handshake.hpp", "<code>Hello</code>, <code>Welcome</code>, <code>Handshake</code>"),
        (D + "typed/typed.hpp", "typed topics, typed loans and samples, snapshots"),
    ]),
    ("Shared headers: include/zc/core/", [
        ("include/zc/core/types.hpp", "<code>Mask</code>, <code>bit()</code>, <code>kNone</code>, <code>kCacheLine</code>"),
        ("include/zc/core/index_ring.hpp", "a power-of-two index ring"),
        ("include/zc/core/split_ring_layout.hpp", "the split-ring wire structs (<code>Desc</code>, <code>Avail</code>, <code>Used</code>)"),
    ]),
    ("Programs", [("examples/mvp/" + uc["mvp"].split("/")[-1], uc["title"]) for uc in USECASES] + [
        ("examples/thread_pubsub.cpp", "threads, with statistics"),
        ("examples/process_pubsub.cpp", "processes, with a forked subscriber"),
        ("examples/typed_pubsub.cpp", "typed samples from the IDL"),
    ]),
    ("Tests", [
        ("tests/testing.hpp", "the test macros"),
        ("tests/test_main.cpp", "the test runner"),
        ("tests/direct/support.hpp", "topic configurations and helpers of the tests"),
        ("tests/direct/common/test_intrusive_list.cpp", "the intrusive list"),
        ("tests/direct/memory/test_layout.cpp", "pinned sizes and words"),
        ("tests/direct/communication/test_ledger.cpp", "the buffer ledger"),
        ("tests/direct/communication/test_ring.cpp", "the split ring and its checks"),
        ("tests/direct/communication/test_publisher.cpp", "the data path, isolation, misuse"),
        ("tests/direct/communication/test_latest.cpp", "latest delivery; threads"),
        ("tests/direct/control/test_membership.cpp", "slots, epochs, phases"),
        ("tests/direct/control/test_lifecycle.cpp", "joins, leaves, resets, forged and stale writes"),
        ("tests/direct/posix/test_posix.cpp", "processes, sealing, read-only mappings, pidfds"),
        ("tests/direct/typed/test_typed.cpp", "typed topics, arena, views, snapshots"),
        ("tests/compile_fail/overcommitted.cpp", "an overcommitted pool must not compile"),
    ]),
    ("IDL", [
        ("tools/zidl/zidl.py", "the generator"),
        ("tools/zidl/test_zidl.py", "its tests"),
        ("idl/demo.zidl", "the example interface"),
        ("idl/demo.zidl.hpp", "what zidl generates from it (checked by ctest)"),
    ]),
    ("Benchmarks and analysis", [
        ("bench/bench_direct.cpp", "threads: latency and throughput"),
        ("bench/bench_ipc.cpp", "processes: ping-pong"),
        ("bench/bench_floor.cpp", "the hardware floor: one cache line between two cores"),
        ("bench/run_bench_ipc.py", "runs the process benchmark"),
        ("bench/run_pingpong_vs_iceoryx2.sh", "the comparison with iceoryx2"),
        ("analysis/iceoryx2/patch_iceoryx2.py", "instruments an iceoryx2 checkout for the cost analysis"),
        ("analysis/iceoryx2/iceoryx2_cost.rs", "iceoryx2's cost per sample, single core"),
        ("analysis/iceoryx2/zc_cost.cpp", "the same for zec_direct"),
        ("analysis/iceoryx2/replay_protocols.cpp", "both protocols replayed on the same machinery"),
    ]),
    ("Documentation", [
        ("README.md", "overview, layout, build"),
        ("docs/zc_direct.html", "design internals: protocols, bookkeeping, performance"),
        ("docs/src/gen.py", "builds the design internals: <code>python3 src/gen.py</code>"),
        ("docs/idl.html", "the IDL chain, from model to deployment: a design draft"),
        ("docs/idl/gen.py", "builds it: <code>python3 idl/gen.py</code>, after <code>idl/prototype/run.sh</code>"),
        ("docs/kb/README.md", "the knowledge base: the project's decisions and findings, in short notes"),
        (G + "gen.py", "builds this page: <code>python3 guide/gen.py</code>"),
        (G + "site.json", "the checkout the pages are cut from, the repository that source links point to"),
        (G + "api.py", "the API reference, checked against the headers"),
        (G + "cxxscan.py", "finds the public declarations of the headers"),
        (G + "usecases.py", "snippets, stand-alone diagrams, this table"),
        (G + "diagrams.py", "diagram building blocks"),
        (G + "uc_delivery.py", "use cases 1 to 5"),
        (G + "uc_typed.py", "use cases 6 to 8"),
        (G + "uc_isolation.py", "use cases 9 to 14"),
        (G + "comparison.py", "the comparison with other libraries"),
        (G + "data/pingpong_iceoryx2.json", "the measured numbers"),
        (G + "page.html", "page template"),
        (G + "guide.css", "styles"),
        (G + "guide.js", "diagrams, snippets, search"),
    ]),
]
