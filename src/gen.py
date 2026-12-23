#!/usr/bin/env python3
"""Builds zc_direct.html, the design page of zec_direct: content, diagrams and code snippets taken
from the sources at build time, benchmark tables from bench_final.json.

    python3 src/gen.py           write zc_direct.html
    python3 src/gen.py --check   exit 1 when zc_direct.html is not what the sources give

The sources and the source links are those of the guide: the zec_direct checkout and the
repository that guide/site.json names (see guide/gen.py).
"""
import argparse
import html
import json
import os
import pathlib
import re
import statistics as st
import sys

HERE = pathlib.Path(__file__).resolve().parent
DOCS = HERE.parent  # the documentation repository: index.html, zc_direct.html, src/, guide/
OUT = DOCS / "zc_direct.html"
BENCH = json.loads((HERE / "bench_final.json").read_text())

SITE_JSON = DOCS / "guide" / "site.json"
SITE = json.loads(SITE_JSON.read_text())
REPO = SITE.get("repository", "").strip().rstrip("/")
REF = SITE.get("ref", "main").strip() or "main"

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--check", action="store_true", help="do not write; exit 1 when zc_direct.html is stale")
ap.add_argument("--source", help="the zec_direct checkout (default: see guide/site.json, ../zec_direct)")
ARGS = ap.parse_args()
# As in guide/gen.py: --source or $ZEC_DIRECT_ROOT (relative to the working directory), "source" in
# site.json (relative to site.json), or ../zec_direct next to the documentation repository.
if ARGS.source or os.environ.get("ZEC_DIRECT_ROOT"):
    ROOT = pathlib.Path(ARGS.source or os.environ["ZEC_DIRECT_ROOT"]).expanduser().resolve()
elif SITE.get("source"):
    ROOT = (SITE_JSON.parent / pathlib.Path(SITE["source"]).expanduser()).resolve()
else:
    ROOT = DOCS.parent / "zec_direct"
if not ROOT.is_dir():
    print(f"gen.py: zec_direct checkout not found at {ROOT}; use --source", file=sys.stderr)
    sys.exit(2)


def href(path, first=None, last=None):
    # A file or folder of zec_direct: in the repository of site.json, or in the local checkout.
    if not REPO:
        return ROOT.as_uri() + "/" + path
    anchor = ""
    if first:
        anchor = f"#L{first}" + (f"-L{last}" if last and last != first else "")
    kind = "tree" if (ROOT / path).is_dir() else "blob"
    return f"{REPO}/{kind}/{REF}/{path.rstrip('/')}{anchor}"

# ------------------------------------------------------------------ snippets

def lines_of(path):
    return (ROOT / path).read_text().split("\n")


def find(lines, pattern, start=0):
    # Columns are aligned by the formatter: a space inside a pattern matches any run of spaces. The
    # leading indentation (right after ^ or at the start) still has to match exactly.
    rx = re.compile(re.sub(r"(?<=[^\s^]) +", " +", pattern))
    for i in range(start, len(lines)):
        if rx.search(lines[i]):
            return i
    raise KeyError(f"pattern not found: {pattern!r}")


def block_end(lines, i):
    depth, seen = 0, False
    for j in range(i, len(lines)):
        code = re.sub(r'"(\\.|[^"\\])*"', '""', lines[j])
        code = re.sub(r"'(\\.|[^'\\])'", "''", code)
        code = re.sub(r"//.*", "", code)
        for ch in code:
            if ch == "{":
                depth, seen = depth + 1, True
            elif ch == "}":
                depth -= 1
        if seen and depth == 0:
            return j
    raise KeyError(f"no block end after line {i + 1}")


def comments_above(lines, i):
    while i > 0 and lines[i - 1].strip().startswith("//"):
        i -= 1
    return i


SNIPPETS = []

# Where the files of zc::direct went when they were split into units: a snippet looks in each
# candidate and takes the first file that contains its start pattern.
_D = "include/zc/direct/"
MOVED = {
    _D + "objects.hpp": [_D + "memory/layout.hpp", _D + "memory/words.hpp"],
    _D + "config.hpp": [_D + "config/traits.hpp", _D + "config/config.hpp"],
    _D + "publisher.hpp": [_D + "communication/publisher.hpp", _D + "communication/channel_tx.hpp",
                           _D + "communication/buffer_ledger.hpp", _D + "communication/wake_protocol.hpp",
                           _D + "control/membership.hpp"],
    _D + "subscriber.hpp": [_D + "communication/subscriber.hpp", _D + "control/subscription.hpp",
                            _D + "control/subscriber_state.hpp", _D + "common/intrusive_list.hpp"],
    _D + "ring.hpp": [_D + "communication/tx_ring.hpp", _D + "communication/rx_ring.hpp"],
    _D + "proof.hpp": [_D + "control/proof_of_death.hpp"],
    _D + "wakeup.hpp": [_D + "posix/futex.hpp"],
    _D + "local.hpp": [_D + "rendezvous/local_domain.hpp"],
    _D + "posix/topic.hpp": [_D + "rendezvous/topic_server.hpp", _D + "rendezvous/topic_client.hpp",
                             _D + "rendezvous/handshake.hpp", _D + "posix/unix_socket.hpp"],
    _D + "topic_name.hpp": [_D + "config/topic_name.hpp"],
    _D + "seal.hpp": [_D + "posix/pages.hpp"],
    "include/zc/containers.hpp": ["include/zc/core/index_ring.hpp"],
}


def resolve(path, start):
    candidates = MOVED.get(path, [path])
    if start is None:
        return candidates[0]
    for c in candidates:
        try:
            find(lines_of(c), start)
            return c
        except (KeyError, FileNotFoundError):
            continue
    raise KeyError(f"pattern not found in {candidates}: {start!r}")


def snip(sid, title, path, start, end=None, *, block=False, comments=True, until=False,
         plus=0, hl=None, whole=False, after=0):
    path = resolve(path, start)
    lines = lines_of(path)
    if whole:
        s, e = 0, len(lines) - 1
        while e > 0 and not lines[e].strip():
            e -= 1
    else:
        i = find(lines, start)
        s = comments_above(lines, i) if comments else i
        if block:
            e = block_end(lines, find(lines, end, i) if end else i)
        elif end is not None:
            e = find(lines, end, i + 1 if after == 0 else i + after)
            if until:
                e -= 1
        else:
            e = i
        e += plus
    # Working notes of the authors ("// TODO ...") are not part of the documentation.
    text = "\n".join(l for l in lines[s:e + 1] if not re.match(r"\s*// TODO", l))
    if "</script" in text:
        raise ValueError(sid)
    SNIPPETS.append((sid, title, path, s + 1, e + 1, hl, text))


D = "include/zc/direct/"
# objects
snip("o-pubblock", "PublisherBlock: written by the publisher only", D + "objects.hpp",
     r"  // ---- PublisherBlock: written by the publisher only", r"^  struct PublisherBlock \{",
     block=True, comments=False, hl=r"status|tag|seq\[")
snip("o-pool", "Pool: the sample buffers", D + "objects.hpp", r"  // ---- Pool: written by the publisher only",
     r"^  struct Pool \{", block=True, comments=False)
snip("o-subblock", "SubscriberBlock: written by one subscriber incarnation only", D + "objects.hpp",
     r"  // ---- SubscriberBlock", r"^  struct SubscriberBlock \{", block=True, comments=False)
snip("o-mailbox", "Mailbox: one word per pair", D + "objects.hpp", r"  // ---- Mailbox", r"^  struct Mailbox \{",
     block=True, comments=False)
snip("o-offer", "The mailbox word", D + "objects.hpp", r"^// Latest delivery hands one descriptor over",
     r"^constexpr std::uint64_t offer_seq", comments=False)
snip("o-check", "Layout::check: every object is checked before use", D + "objects.hpp",
     r"  template <class Object> static bool check\(const Object &object\)", block=True)
# config
snip("c-traits", "Traits: the configuration rules, checked once", D + "config.hpp",
     r"^template <class Cfg> struct Traits \{", block=True, hl=r"kIsolationMinimum|kReapBatch|kIsolated")
# publisher
P = D + "publisher.hpp"
snip("p-loan", "Publisher::loan", P, r"\[\[nodiscard\]\] Loan loan\(\) \{", block=True, hl=r"tend|kWorking")
snip("p-publish", "Publisher::publish", P, r"PublishResult publish\(Loan &&loan", block=True,
     hl=r"refuse\(|deliver\(")
snip("p-attach", "Publisher::attach: a fresh incarnation on a free slot", P,
     r"std::uint32_t attach\(unsigned slot", block=True, hl=r"slot_free|epoch")
snip("p-reset", "Publisher::reset: only with a proof for the current epoch", P,
     r"  bool reset\(const ProofOfDeath &proof\)", block=True)
snip("p-tend", "Publisher::tend: membership and batched returns", P, r"  void tend\(unsigned batch\)",
     block=True, hl=r"batch")
snip("p-room", "ChannelTx::room", P, r"  Room room\(Ledger &ledger\)", block=True)
snip("p-deliver", "ChannelTx::deliver: queue delivery", P, r"  Outcome deliver\(Ledger &ledger, std::uint16_t id",
     block=True, hl=r"gap|tag|kLongGap")
snip("p-offer-latest", "ChannelTx::offer_latest", P, r"  Outcome offer_latest\(", block=True,
     hl=r"withdraw_offer|pack_offer")
snip("p-withdraw", "ChannelTx::withdraw_offer: whoever exchanges first owns it", P,
     r"  bool withdraw_offer\(Ledger &ledger\)", block=True, hl=r"exchange|revoke|return false")
snip("p-returns", "ChannelTx::collect_returns", P, r"  bool collect_returns\(Ledger &ledger\)", block=True,
     hl=r"drop_holder|kCorrupt")
snip("p-admit", "Publisher::admit: Membership decides, ChannelTx follows", P, r"ZC_COLD void admit\(unsigned c\)",
     block=True, hl=r"membership_|set_delivery|fault")
snip("p-membership-admit", "Membership::admit: the join is checked against the epoch", P,
     r"  ZC_COLD Admission admit\(unsigned slot, Delivery &delivery\)", block=True,
     hl=r"join_epoch|kBadDelivery")
snip("p-close", "Publisher::close: an incarnation ends, its buffers come back", P,
     r"ZC_COLD void close\(unsigned c, ChannelPhase phase\)", block=True)
snip("p-wake", "WakeProtocol::wake", P, r"  static void wake\(", block=True, hl=r"fence|sleeping|futex")
snip("p-dtor", "Publisher destructor", P, r"  ~Publisher\(\) \{", block=True)
# subscriber
S = D + "subscriber.hpp"
snip("s-take-raw", "Subscriber::take_raw: queue and latest", S, r"ZC_HOT_INLINE bool take_raw\(Raw &out\)",
     block=True, hl=r"posted_seq_ \+ 1|exchange|relaxed\) == 0|buffer_of")
snip("s-release", "Subscriber::release", S, r"  void release\(Sample &s\) \{", block=True)
snip("s-meet", "Subscription::meet_publisher: type and integrity", S, r"  bool meet_publisher\(\) \{",
     block=True, hl=r"zero_copy_|type_id")
snip("s-join", "Subscription::join", S, r"  void join\(\) \{", block=True)
snip("s-refresh", "Subscription::refresh: one load while all is well", S,
     r"  template <class Waiting> SubscriberState refresh", block=True, hl=r"channel_status")
snip("s-wait", "Subscriber::wait_for", S, r"  bool wait_for\(std::chrono::nanoseconds timeout\)", block=True,
     hl=r"sleeping|fence|futex_wait")
snip("s-leave", "Subscriber::leave", S, r"  void leave\(\) \{", block=True)
# ring
R = D + "ring.hpp"
snip("r-prepare", "TxRing::prepare and expose", R, r"  // Writes a descriptor without showing it",
     r"avail_->idx\.store\(avail_idx_, std::memory_order_release\);", comments=False, plus=1,
     hl=r"tag|idx\.store")
snip("r-reap", "TxRing::reap: every return checked", R, r"template <class F> Reap reap\(F &&returned\)",
     block=True, hl=r"kCorrupt")
snip("r-rx-take", "RxRing::take", R, r"  bool take\(Taken &out\) noexcept \{", block=True,
     hl=r"pending > N|fail")
snip("r-rx-accept", "RxRing::accept", R, r"  bool accept\(std::uint16_t id, Taken &out\) noexcept", block=True,
     hl=r"held_\[id\]|load_once")
snip("r-give-back", "RxRing::give_back", R, r"  bool give_back\(std::uint16_t id, std::uint32_t len\) noexcept",
     block=True, hl=r"refused_|held_\[id\]")
# others
snip("pr-proof", "ProofOfDeath", D + "proof.hpp", r"^class ProofOfDeath \{", block=True, hl=r"pidfd")
snip("w-futex", "futex wait and wake", D + "wakeup.hpp", r"^// Sleeps while .word. still equals",
     r"^inline void futex_wake_all", block=True, comments=False)
snip("l-serve", "LocalDomain::serve", D + "local.hpp", r"  void serve\(PublisherT &pub\) override \{",
     block=True, hl=r"unverified|attach")
snip("m-create", "posix::create_sealed", D + "posix/memfd.hpp", r"^inline Fd create_sealed", block=True,
     hl=r"F_SEAL")
snip("m-reopen", "posix::reopen_read_only", D + "posix/memfd.hpp", r"^inline Fd reopen_read_only",
     block=True, hl=r"O_RDONLY")
snip("m-map", "posix::Mapping::map: seals and size first", D + "posix/memfd.hpp",
     r"  static Mapping map\(const Fd &fd", block=True, hl=r"F_SEAL_SHRINK|st_size")
T = D + "posix/topic.hpp"
snip("t-handshake", "posix::Handshake", T, r"^enum class Handshake", block=True)
snip("t-welcome", "TopicServer::welcome", T, r"  bool welcome\(PublisherT &pub, Waiting &w\)", block=True,
     hl=r"refuse\(|attach|peer_pidfd|block_ro_")
snip("t-watch", "TopicServer::watch: reset on proof of death", T, r"  void watch\(PublisherT &pub\)",
     block=True, hl=r"from_pidfd|reset")
snip("t-connect", "TopicClient::connect", T, r"  Handshake connect\(const Options &o\)", block=True,
     hl=r"create_sealed|reopen_read_only|kReadOnly")
# bookkeeping: the private records of every party
snip("b-pub-members", "Publisher: every private record", P, r"^  Block \*block_;",
     r"^  BufferLedger<Tr::kPool, Tr::kWorking> ledger_;", comments=False,
     hl=r"membership_|tx_|ledger_")
snip("b-offer", "ChannelTx::Offer: what waits in the mailbox", P, r"^  struct Offer \{", block=True, comments=False)
snip("b-channel", "ChannelTx: one record per slot", P, r"^  unsigned slot_ = 0;", r"^  ChannelStats stats_;",
     comments=False, hl=r"held_|next_seq_|posted_seq_|offer_|delivery_")
snip("b-ledger", "BufferLedger: the only ways a buffer changes role", P,
     r"^  // ---- loans: the application writes a buffer", r"^  // ---- numbers", until=True, comments=False,
     plus=-1, hl=r"in_free_|loaned_|holders_|generation_|loans_out_")
snip("b-members-ledger", "BufferLedger: its private records", P, r"^  void push_free\(std::uint16_t id\)",
     r"^  unsigned loans_out_ = 0;", comments=False, hl=r"in_free_|loaned_|holders_|generation_|free_;|loans_out_")
snip("b-check", "Publisher::check_invariants", P, r"^  bool check_invariants\(\) const \{", block=True,
     hl=r"held|audit|in_flight")
snip("b-audit", "BufferLedger::audit: exactly one role per buffer", P,
     r"^  template <std::size_t N> bool audit", block=True, hl=r"roles|kPool")
snip("b-ctor", "Publisher constructor: incarnation and epochs", P, r"^  Publisher\(const Wiring &w",
     r"membership_\(w\.block\) \{", block=True, comments=False, hl=r"incarnation|restart|fill|kReady")
snip("b-membership", "Membership: private records of the slots", P, r"^  struct Slot \{",
     r"^  Mask wakeups_ = 0;", comments=False, hl=r"phase|epoch|serving_|open_|wakeups_")
snip("b-txring", "TxRing: private arrays, one entry per descriptor", R, r"^  enum class State : std::uint8_t \{ kFree",
     r"^  std::uint16_t last_used_ = 0;", comments=False,
     hl=r"free_\[|state_\[|cookie_\[|free_count_|avail_idx_|last_used_")
snip("b-rxring", "RxRing: private records of the subscriber half", R, r"^  const virtio::Desc \*desc_ = nullptr;",
     r"^  std::uint32_t refused_ = 0;", comments=False, hl=r"held_|in_flight_|last_avail_|used_idx_|broken_")
snip("b-state-enum", "SubscriberState and Refusal", S, r"^enum class SubscriberState", r"^enum class Refusal",
     comments=False, until=True, plus=-1)
snip("b-sub-members", "Subscriber: every private record", S, r"^  Wiring w_;", r"^  SubscriberStats stats_;",
     comments=False, hl=r"subscription_|last_seq_|posted_seq_|live_|leaving_")
snip("b-subscription-members", "Subscription: the join state of one incarnation", S, r"^  Terms t_;",
     r"^  std::uint32_t epoch_ = 0;", comments=False,
     hl=r"epoch_|incarnation_|zero_copy_|publisher_met_|state_")
snip("b-sample-list", "IntrusiveList: the list of live Samples", S, r"^template <class T> class IntrusiveList",
     block=True, hl=r"head_")
snip("o-header", "Layout::Header: the publisher's identity", D + "objects.hpp", r"^  struct Header \{", block=True,
     comments=False)
snip("o-channel", "Layout::Channel: the words of one channel", D + "objects.hpp", r"^  struct Channel \{", block=True,
     comments=False, hl=r"status|wake|dropped|superseded|seq\[")
snip("c-indexring", "IndexRing: the FIFO of free buffers", "include/zc/containers.hpp",
     r"^template <std::size_t Cap> class IndexRing", block=True, comments=True)
snip("t-socket-addr", "detail::socket_address: an abstract name", D + "posix/topic.hpp",
     r"^inline socklen_t socket_address", block=True, hl=r"sun_path|AF_UNIX")
snip("t-send-fds", "detail::send_with_fds: descriptors travel as ancillary data", D + "posix/topic.hpp",
     r"^inline bool send_with_fds", block=True, hl=r"SCM_RIGHTS")
snip("t-ctor", "TopicServer constructor: objects and the listening socket", D + "posix/topic.hpp",
     r"^  explicit TopicServer\(std::string topic", r"opts_\(o\) \{", block=True, comments=False,
     hl=r"create_sealed|reopen_read_only|SOCK_|bind|listen")
snip("t-pending", "TopicServer::pending: the countdown", D + "posix/topic.hpp",
     r"^  bool pending\(\) const override \{", block=True, hl=r"countdown_")
snip("t-records", "TopicServer: Client and Waiting records", D + "posix/topic.hpp", r"^  struct Client \{",
     r"^  void accept_new\(\) \{", comments=False, until=True, plus=-1)
snip("t-server-members", "TopicServer: members", D + "posix/topic.hpp", r"^  Mapping block_map_;",
     r"^  mutable unsigned countdown_ = 1;", comments=False)
snip("t-client-members", "TopicClient: members", D + "posix/topic.hpp", r"^  Handshake status_ = Handshake::kProtocol;",
     r"^  std::optional<SubscriberT> sub_;", comments=False, hl=r"sub_")
snip("l-members", "LocalDomain: members", D + "local.hpp", r"^  std::array<std::atomic<bool>, kSlots> claimed_",
     r"^  Registration \*all_ = nullptr;", comments=False)
snip("l-registration", "LocalDomain::Registration: one subscriber incarnation", D + "local.hpp",
     r"^    LocalDomain \*domain;", r"^    Registration \*next = nullptr;", comments=False)
# the integrity gate
snip("s-take", "Subscriber::take: zero copy only when the gate allows it", S,
     r"  std::optional<Sample> take\(\) \{", block=True, hl=r"zero_copy_allowed|kZeroCopyForbidden")
snip("s-take-copy", "Subscriber::take_copy: a private copy", S,
     r"  std::optional<CopyInfo> take_copy\(void \*destination, std::size_t capacity\) \{", block=True,
     hl=r"memcpy|give_back")
snip("n-check", "check_topic_name", D + "topic_name.hpp", r"^constexpr TopicNameCheck check_topic_name",
     block=True)
snip("x-seal", "posix/pages.hpp", D + "seal.hpp", None, whole=True)
# the IDL layer above the library: zc::idl uses the public API of zc::direct only
IO = "include/zc/idl/io.hpp"
snip("idl-writer", "Writer: a TopicServer and its Publisher", IO,
     r"^template <class Channel, class View> class Writer \{", r"^  using Pub ",
     hl=r"posix::TopicServer|direct::Publisher<")
snip("idl-reader", "Reader: a TopicClient and its Subscriber", IO,
     r"^template <class Setup, class View> class Reader \{", r"^  using Sub ",
     hl=r"posix::TopicClient|direct::Subscriber<")
snip("idl-allow", "Writer::allow: the slot table admits uids", IO,
     r"^  static bool allow\(const ucred &peer, void \*context\) \{", block=True, hl=r"kSlotTable|s\.uid")
snip("idl-history", "Writer::give_history: the last samples for a new subscriber", IO,
     r"^  void give_history\(\) \{", block=True, hl=r"epoch\(s\)|pub_\.loan|pub_\.publish")
snip("idl-take", "Reader::take: in place, snapshot or partial snapshot", IO, r"^  Taken take\(\) \{", block=True,
     hl=r"take_copy\(|subscriber\(\)\.take\(\)|copy_read\(|judge\(")
snip("idl-copy-read", "Reader::copy_read: a partial snapshot", IO,
     r"^  static void copy_read\(std::byte \*to, const std::byte \*from\) \{", block=True,
     hl=r"kHeaderBytes|r\.capacity")
snip("idl-judge", "Reader::judge: the checks before the application", IO,
     r"^  Verdict judge\(const std::byte \*data, std::size_t size\) const \{", block=True,
     hl=r"Verdict::k|::check\(")
snip("idl-list-view", "List::view: the count is read once", "include/zc/idl/plain.hpp",
     r"^  Span<T> view\(\) const \{", block=True, hl=r"load_once|n < N")
# examples and tests
snip("e-thread", "examples/thread_pubsub.cpp", "examples/thread_pubsub.cpp",
     r'  zd::LocalDomain<Cfg> domain\("/demo/readings"\);', r"^  std::thread t_hung", comments=False,
     until=True, hl=r"subscribe|publisher\(\)|wait_for|kLatest")
snip("e-ipc-client", "examples/process_pubsub.cpp: subscriber process", "examples/process_pubsub.cpp",
     r"^int read_to_the_end\(const std::string &topic, std::uint32_t slot\)", block=True,
     hl=r"Client client|take\(\)|publisher_alive")
snip("e-ipc-server", "examples/process_pubsub.cpp: publisher process", "examples/process_pubsub.cpp",
     r"  zp::TopicServer<Cfg> server\(topic\);", r"      \(void\)pub\.publish\(std::move\(loan\), sizeof m\);",
     comments=False, plus=1, hl=r"TopicServer|publisher\(\)|loan\(\)|publish\(")
TL = "tests/direct/"
def test(sid, name, path):
    snip(sid, f"test: {name}", TL + path, rf"^ZT_TEST\({name}\)", block=True)
test("t-forged", "direct_a_forged_return_cuts_off_only_the_offender_and_frees_what_it_held", "control/test_lifecycle.cpp")
test("t-mailbox", "direct_a_corrupted_mailbox_cuts_off_only_that_channel", "control/test_lifecycle.cpp")
test("t-stale", "direct_a_stale_incarnation_cannot_disturb_its_successor", "control/test_lifecycle.cpp")
test("t-restart", "direct_a_publisher_restart_is_noticed_by_its_subscribers", "communication/test_publisher.cpp")
test("t-drain", "direct_samples_published_before_the_publisher_stops_are_still_taken", "communication/test_publisher.cpp")
test("t-cannot-write", "posix_a_subscriber_process_reads_in_place_and_cannot_write_anything_shared",
     "posix/test_posix.cpp")


def snippets_html():
    out = []
    for sid, title, path, s, e, hl, text in SNIPPETS:
        attrs = (f'id="{sid}" data-title="{html.escape(title)}" '
                 f'data-src="{html.escape(path)}:{s}-{e}" data-href="{html.escape(href(path, s, e))}"')
        if hl:
            attrs += f' data-hl="{html.escape(hl)}"'
        out.append(f'<script type="text/x-code" {attrs}>\n{text}\n</script>')
    return "\n".join(out)

# ------------------------------------------------------------------ tables

def f0(x):
    return f"{x:,.0f}".replace(",", " ")


def us(ns):
    return f"{ns / 1000:.2f} µs" if ns < 10000 else f"{ns / 1000:.0f} µs"


def bar(value, top, cls=""):
    return f'<span class="bar {cls}" style="width:{max(2, 200 * value / top):.0f}px"></span>'


pp = BENCH["pingpong"]          # iceoryx2's loop: loan before waiting
meta = BENCH["pingpong_meta"]
ZC = pp["zc"]["half_rtt_mean_ns"]
FLOOR = pp["floor"]["half_rtt_mean_ns"]
ICE = pp["ice_ipc"]["half_rtt_mean_ns"]
top = max(v["half_rtt_mean_ns"] for v in pp.values())
def pp_row(name, k, cls="", hl=False):
    r = pp[k]
    cell = lambda f: f"{r[f]:.0f} ns" if f in r else "—"
    runs = r["runs"]
    return (f"<tr{' class=hl' if hl else ''}><td>{name}</td><td class='num'><b>{r['half_rtt_mean_ns']:.0f} ns</b></td>"
            f"<td class='num'>{min(runs):.0f}–{max(runs):.0f}</td><td class='num'>{cell('p50')}</td>"
            f"<td class='num'>{cell('p99')}</td><td class='num'>{cell('p999')}</td>"
            f"<td class='num'>{r['half_rtt_mean_ns'] / FLOOR:.1f}×</td>"
            f"<td>{bar(r['half_rtt_mean_ns'], top, cls)}</td></tr>")
PERF_PINGPONG = ("<div class='scrollx'><table><tr><th>Variant</th><th class='num'>mean</th><th class='num'>runs</th><th class='num'>p50</th>"
                 "<th class='num'>p99</th><th class='num'>p99.9</th><th class='num'>× floor</th><th>mean</th></tr>" +
                 pp_row("zc direct", "zc", "", True) +
                 pp_row("iceoryx2 v0.10.1, <code>ipc::Service</code>", "ice_ipc", "ice") +
                 pp_row("iceoryx2 v0.10.1, <code>ipc_threadsafe::Service</code>", "ice_ipc_threadsafe", "ice") +
                 pp_row("hardware floor: one cache line, no protocol (<code>bench_floor</code>)", "floor", "floor") + "</table></div>")

W = BENCH["why"]
W_GAP = W["real"]["ice"] - W["real"]["zc"]
W_PROTO = W["replay"]["ice"] - W["replay"]["zc"]
W_CODE = (W["real"]["ice"] - W["replay"]["ice"]) - (W["real"]["zc"] - W["replay"]["zc"])
assert W_PROTO + W_CODE == W_GAP
W_VALUES = {
 "W_REPS": str(W["reps"]), "W_ZC": str(W["real"]["zc"]), "W_ICE": str(W["real"]["ice"]),
 "W_FLOOR": str(W["real"]["floor"]), "W_RZC": str(W["replay"]["zc"]), "W_RICE": str(W["replay"]["ice"]),
 "W_SZC": str(W["real"]["zc"] - W["replay"]["zc"]), "W_SICE": str(W["real"]["ice"] - W["replay"]["ice"]),
 "W_GAP": str(W_GAP), "W_PROTO": str(W_PROTO), "W_CODE": str(W_CODE),
 "W_ST_ZC": "–".join(f"{v:.0f}" for v in W["single_core"]["zc_ns_range"]), "W_ST_ICE": f"{W['single_core']['ice_ns']:.0f}",
 "W_I_ZC": str(W["single_core"]["zc_instr"]), "W_I_ICE": f"{W['single_core']['ice_instr']:,}".replace(",", " "),
 "W_I_X": f"{W['single_core']['ice_instr'] / W['single_core']['zc_instr']:.1f}",
 "W_ALLOC": str(W["single_core"]["ice_alloc_instr"]),
 "W_LAYOUT": str(W["variants"]["layout"]), "W_PROBE": str(W["variants"]["probe"]), "W_VREPS": str(W["variants"]["reps"]),
 "W_REAP_ZC": str(W["replay"]["zc-reap"]), "W_REAP_DELTA": str(W["replay"]["zc-reap"] - W["replay"]["zc"]),
 "W_NORECL_DELTA": str(W["replay"]["ice"] - W["replay"]["ice-norecl"]),
 "W_LOCKED_MAX": str(max(W["replay"]["ice"] - W["replay"][k] for k in ("ice-nolocal", "ice-nocas", "ice-plain"))),
}

sizes = BENCH["pingpong_sizes"]
size_keys = sorted(sizes["rows"]["zc"], key=int)
def size_row(name, k, hl=False):
    r = sizes["rows"][k]
    return (f"<tr{' class=hl' if hl else ''}><td>{name}</td>" +
            "".join(f"<td class='num'>{r[s]['median']:.0f} ns</td>" for s in size_keys) +
            f"<td class='num'>{sizes['rows']['ice_ipc']['64']['median'] / r['64']['median']:.1f}×</td></tr>")
PERF_ICE_SIZES = ("<div class='scrollx'><table><tr><th>Payload</th>" +
                  "".join(f"<th class='num'>{s} B</th>" for s in size_keys) +
                  "<th class='num'>iceoryx2 <code>ipc</code> ÷ this, 64 B</th></tr>" +
                  size_row("zc direct", "zc", True) +
                  size_row("iceoryx2 v0.10.1, <code>ipc::Service</code>", "ice_ipc") +
                  size_row("iceoryx2 v0.10.1, <code>ipc_threadsafe::Service</code>", "ice_ipc_threadsafe") +
                  "</table></div>")

rates = BENCH["rates"]
rate_rows = "".join(f"<tr><td>{1000 / int(period):.1f} M/s</td>"
                    f"<td class='num'>{r['p50']:.0f} / {r['p99']:.0f} / {r['p999']:.0f}</td>"
                    f"<td class='num'>{r['dropped_pct']:.2f}%</td></tr>"
                    for period, r in ((p, rates[p]) for p in ("1000", "400", "250", "200")))
PERF_RATES = ("<p><b>One-way latency at a fixed rate</b> (the publisher's timestamp to the subscriber's take):</p>"
              "<table style='width:auto'><tr><th>Rate</th><th class='num'>p50 / p99 / p99.9, ns</th><th class='num'>lost</th></tr>" +
              rate_rows + "</table>")

sat = BENCH["saturated"]
def sat_row(name, k, note, hl=False):
    r = sat[k]
    return (f"<tr{' class=hl' if hl else ''}><td>{name}</td><td class='num'>{r['sent'] / 1e6:.2f}</td>"
            f"<td class='num'>{r['rate_mmsg']:.2f}</td><td class='num'>{r['dropped_pct']:.1f}%</td>"
            f"<td class='num'>{us(r['p50'])}</td><td class='num'>{us(r['p99'])}</td><td>{note}</td></tr>")
PERF_SAT = ("<p><b>Saturation:</b> the publisher publishes as fast as it can for 1 s.</p>"
            "<table><tr><th>Delivery</th><th class='num'>published, M/s</th><th class='num'>received, M/s</th>"
            "<th class='num'>not received</th><th class='num'>age p50</th><th class='num'>age p99</th><th></th></tr>" +
            sat_row("queue", "zc", "The publisher publishes at its own pace; the subscriber's queue stays full, and losses are counted.", True) +
            sat_row("latest", "zc_latest", "Every sample taken is the newest: one exchange per sample on the mailbox line.") +
            "</table>")

# bench_direct: median of the runs
bd = {}
for out in BENCH["bench_direct_raw"]:
    for line in out.splitlines():
        kv = dict(re.findall(r"(\w+)=([\w.]+)", line))
        key = (kv["bench"], kv["delivery"], kv.get("work_ns", "-"))
        bd.setdefault(key, []).append(kv)
def bmed(key, field):
    return st.median(float(r[field]) for r in bd[key])
COST_Q, COST_L = bmed(("cost", "queue", "-"), "ns_per_sample"), bmed(("cost", "latest", "-"), "ns_per_sample")
slow_rows = []
for d in ("queue", "latest"):
    k = ("stream", d, "2000")
    slow_rows.append(f"<tr{' class=hl' if d == 'latest' else ''}><td>{d}</td><td class='num'>{bmed(k, 'pub_mmsg'):.1f}</td>"
                     f"<td class='num'>{bmed(k, 'got_mmsg'):.2f}</td><td class='num'>{us(bmed(k, 'age_p50'))}</td>"
                     f"<td class='num'>{us(bmed(k, 'age_p99'))}</td></tr>")
PERF_SLOW = ("<table><tr><th>Delivery, subscriber working 2 µs per sample</th><th class='num'>published, M/s</th>"
             "<th class='num'>taken, M/s</th><th class='num'>age p50</th><th class='num'>age p99</th></tr>" +
             "".join(slow_rows) + "</table>")
LATEST_AGE = us(bmed(("stream", "latest", "2000"), "age_p50"))
QUEUE_AGE = us(bmed(("stream", "queue", "2000"), "age_p50"))

FFI = [
 ("ZC-01", "Critical", "A party writes shared memory that another party reads",
  "Memory split by writer; the publisher's objects reach subscribers only through read-only file descriptions; each pair has its own mailbox.",
  ["posix_a_subscriber_process_reads_in_place_and_cannot_write_anything_shared", "posix_a_received_object_can_be_neither_resized_nor_written", "example ipc_direct_pubsub (vandal)"], "Memory"),
 ("ZC-02", "High", "A subscriber forges returns: buffers it does not hold, or on another subscriber's ring",
  "Returns travel only through the subscriber's own block; each entry is checked against private state; a fault cuts off the offender only.",
  ["direct_a_forged_return_cuts_off_only_the_offender_and_frees_what_it_held", "ring_publisher_side_refuses_impossible_returns"], "Memory · Exchange"),
 ("ZC-03", "Critical", "A subscriber checks a sample, then uses it while the publisher can still change it",
  "Integrity gate: zero copy only from a publisher of sufficient integrity, checked copies otherwise; load_once; sealed publishing. Above the library, the views of zc::idl read each count once and bound it by its capacity.",
  ["posix_sealed_publishing_makes_a_published_buffer_read_only_for_the_publisher", "idl_plain_c_reads_in_place_and_as_snapshot", "idl_crc32c_and_views_keep_their_bounds"], "Exchange"),
 ("ZC-04", "Critical", "A party shrinks a shared object with ftruncate(), and every peer that maps it dies of SIGBUS",
  "Every object is a memfd sealed against shrink and grow; seals and size are checked before mapping.",
  ["posix_a_received_object_can_be_neither_resized_nor_written"], "Memory · Timing"),
 ("ZC-05", "High", "A slot is recovered without proof that its subscriber is gone",
  "Fresh objects and a new epoch per incarnation; reset only with a ProofOfDeath for the current epoch (pidfd from the socket).",
  ["posix_a_killed_subscriber_process_is_reset_by_a_verified_proof", "direct_reset_needs_a_proof_for_the_current_incarnation", "direct_a_stale_incarnation_cannot_disturb_its_successor"], "Memory · Exchange"),
 ("ZC-06", "High", "The subscriber's half of the ring trusts what it is given: a flooded index, a descriptor handed out twice, a double release",
  "RxRing: take() bounded by what can be out, duplicate ids refused, give_back() guarded by its own held set.",
  ["ring_subscriber_side_refuses_a_flooded_avail_index_at_once", "ring_subscriber_side_refuses_a_descriptor_handed_out_twice", "ring_subscriber_side_drops_double_and_foreign_releases"], "Timing · Exchange"),
 ("ZC-07", "High", "A subscriber claims a slot by itself, or changes who is connected",
  "Slots assigned by the rendezvous; a join quotes the epoch in the subscriber's own block and is admitted by the publisher.",
  ["direct_a_second_subscriber_for_a_taken_slot_is_refused", "posix_a_subscriber_of_another_layout_type_or_beyond_the_slots_is_refused"], "Exchange"),
 ("ZC-08", "Medium", "Samples are lost silently",
  "Sample numbers in descriptor tags (exact beyond 65534 through a side table); Sample::skipped(); shared dropped and superseded counters.",
  ["direct_loss_is_visible_to_the_subscriber_itself", "direct_a_gap_too_long_for_the_descriptor_tag_is_still_exact", "threads_queue_subscribers_get_samples_intact_in_order_and_accounted"], "Exchange"),
 ("ZC-09", "Medium", "Waking a subscriber blocks the publisher on a lock, or does not reach another process",
  "Futex on a word of the publisher's block; the publisher never blocks, and wakes only subscribers that announced they sleep.",
  ["threads_a_sleeping_subscriber_is_woken_for_every_sample"], "Timing"),
 ("ZC-10", "Medium", "Subscribers do not notice that their publisher restarted",
  "Incarnation in the header; channel words closed on shutdown; publisher_alive() watches the socket.",
  ["direct_a_publisher_restart_is_noticed_by_its_subscribers"], "Timing"),
 ("ZC-11", "Low", "Memory another party can write is read as plain C++ objects",
  "Shared words copied once, whole words at a time, into private memory and checked; offsets, never pointers; tag check per object.",
  ["ring_subscriber_side_refuses_a_descriptor_handed_out_twice", "idl_checks_reject_what_breaks_the_model"], "Exchange"),
 ("ZC-12", "Low", "Parties built with different layouts or configurations attach to the same objects",
  "Fingerprint over every configuration value, object size and the cache line; every object starts with a checked tag.",
  ["direct_attach_refuses_objects_that_are_not_what_the_layout_expects", "posix_a_subscriber_of_another_layout_type_or_beyond_the_slots_is_refused"], "Memory"),
 ("ZC-13", "Medium", "Shared memory is re-initialised while a party still uses it, as when a reset races a join",
  "Shared memory is never re-initialised under a party; a successor brings new objects and is attached only to a free slot.",
  ["direct_a_stale_incarnation_cannot_disturb_its_successor", "direct_leave_returns_everything_and_frees_the_slot"], "Exchange · Timing"),
 ("ZC-14", "High", "A loan is used after it was published, twice, or with another publisher",
  "Move-only RAII loans with a generation; publish() consumes the loan; misuse refused and counted, or trapped.",
  ["direct_loans_are_move_only_and_come_back_when_dropped", "direct_misuse_is_refused_and_counted_never_executed", "direct_a_loan_of_another_publisher_is_refused"], "Memory · Exchange"),
 ("ZC-15", "Medium", "A subscriber relies on a publisher of lower integrity than it needs",
  "The publisher declares its integrity; a subscriber that needs more reads checked copies. The library enforces the level each subscriber states. zidl states it from the deployment, and lets such a subscriber read in place only from a sealed channel.",
  ["idl_plain_c_reads_in_place_and_as_snapshot", "example mvp_mixed_integrity"], "Memory · Exchange"),
 ("ZC-16", "Low", "A publisher loans more buffers than the isolation rule assumes (kWorking)",
  "loan() refuses a loan beyond kWorking (Misuse::kWorkingExceeded): the premise of the isolation rule holds at run time.",
  ["direct_misuse_is_refused_and_counted_never_executed"], "Memory"),
]
FFI_TABLE = ("<div class='scrollx'><table><tr><th colspan='2'>Hazard</th><th>How it is handled</th>"
             "<th>Evidence: tests that fail without it</th><th>Annex D</th></tr>" +
             "".join(f"<tr class='ffirow' id='ffi-{fid}'><td><span class='sev {sev}'>{fid}</span></td>"
                     f"<td>{html.escape(hazard)}</td>"
                     f"<td>{html.escape(how)}</td><td class='small'>{'<br>'.join(f'<code>{html.escape(t)}</code>' if not t.startswith('example') else html.escape(t) for t in tests)}</td>"
                     f"<td class='small'>{annex}</td></tr>" for fid, sev, hazard, how, tests, annex in FFI) +
             "</table></div>")

FILES = [
 ("## zc::direct, by conceptual unit (each unit depends only on the ones before it)", None),
 ("include/zc/direct/direct.hpp", "umbrella header and unit overview"),
 ("## common: nothing below it", None),
 ("include/zc/direct/common/basics.hpp", "ZC_COLD, ZC_HOT_INLINE, kPageSize"),
 ("include/zc/direct/common/hash.hpp", "FNV-1a, for fingerprints and type ids"),
 ("include/zc/direct/common/misuse.hpp", "Misuse kinds, the misuse log and its policy"),
 ("include/zc/direct/common/intrusive_list.hpp", "IntrusiveList: the live Samples of a subscriber"),
 ("## posix: the operating-system calls", None),
 ("include/zc/direct/posix/memfd.hpp", "sealed memfds, read-only reopening, checked mappings"),
 ("include/zc/direct/posix/futex.hpp", "futex wait and wake"),
 ("include/zc/direct/posix/pages.hpp", "PageMemory and mprotect for sealed publishing"),
 ("include/zc/direct/posix/unix_socket.hpp", "abstract socket names, descriptor passing, pidfd of a peer"),
 ("## config: what a topic is configured with", None),
 ("include/zc/direct/config/config.hpp", "the Config contract, Delivery, Integrity"),
 ("include/zc/direct/config/traits.hpp", "Traits: the configuration rules, checked once"),
 ("include/zc/direct/config/topic_name.hpp", "topic naming rules"),
 ("## memory: the shared objects and the words in them", None),
 ("include/zc/direct/memory/words.hpp", "magic, version, phases, the status word and the mailbox word"),
 ("include/zc/direct/memory/checked_load.hpp", "load_once: copy a shared word once, then check the copy"),
 ("include/zc/direct/memory/layout.hpp", "the four shared objects and who writes them; tags, fingerprint, check"),
 ("## control: who is joined, in which state", None),
 ("include/zc/direct/control/membership.hpp", "Membership: slot phases, epochs, status words, masks (publisher side)"),
 ("include/zc/direct/control/subscription.hpp", "Subscription: meet, join, refresh, leave (subscriber side)"),
 ("include/zc/direct/control/subscriber_state.hpp", "SubscriberState and Refusal"),
 ("include/zc/direct/control/rendezvous.hpp", "the Rendezvous interface a publisher is served by"),
 ("include/zc/direct/control/proof_of_death.hpp", "ProofOfDeath"),
 ("## communication: moving samples", None),
 ("include/zc/direct/communication/tx_ring.hpp", "TxRing: the publisher's half of a channel's split ring"),
 ("include/zc/direct/communication/rx_ring.hpp", "RxRing: the subscriber's half"),
 ("include/zc/direct/communication/buffer_ledger.hpp", "BufferLedger: free, loaned or held, for every buffer"),
 ("include/zc/direct/communication/channel_tx.hpp", "ChannelTx: one channel's delivery; ChannelStats"),
 ("include/zc/direct/communication/wake_protocol.hpp", "WakeProtocol: the sleep and wake halves of wait_for"),
 ("include/zc/direct/communication/publisher.hpp", "Publisher, Loan, PublishResult"),
 ("include/zc/direct/communication/subscriber.hpp", "Subscriber, Sample"),
 ("## rendezvous: how the two sides find each other", None),
 ("include/zc/direct/rendezvous/local_domain.hpp", "LocalDomain: the rendezvous for threads of one process"),
 ("include/zc/direct/rendezvous/handshake.hpp", "Handshake results and the Hello and Welcome messages"),
 ("include/zc/direct/rendezvous/topic_server.hpp", "TopicServer: the publisher process's rendezvous"),
 ("include/zc/direct/rendezvous/topic_client.hpp", "TopicClient: the subscriber process's rendezvous"),
 ("## core vocabulary (zc/core)", None),
 ("include/zc/core/types.hpp", "Mask, bit, kNone, small shared types"),
 ("include/zc/core/index_ring.hpp", "IndexRing: the FIFO of free buffers"),
 ("include/zc/core/split_ring_layout.hpp", "the split-ring wire structs"),
 ("## the IDL layer above the library: zc::idl uses only the public API of zc::direct", None),
 ("include/zc/idl/io.hpp", "Writer (TopicServer and Publisher), Reader (TopicClient and Subscriber): slot table, history, CRC, the three ways to take, checks"),
 ("include/zc/idl/plain.hpp", "the plain C containers List, Text, Map and Optional, and the Span their views return"),
 ("include/zc/idl/columns.hpp", "what the views of a representation of its own are made of: load and store, encodings, Column, SortedMap"),
 ("include/zc/idl/crc32c.hpp", "CRC-32C (Castagnoli)"),
 ("tools/zidl/zidl.lua", "zidl, the IDL compiler (Lua 5.4): the command line"),
 ("tools/zidl/dsl.lua", "the front end: runs each spec file in a sandbox of its own"),
 ("tools/zidl/check.lua", "the checks, and every number the reports and the generated code use"),
 ("tools/zidl/report.lua", "the reports: sizing, flow, layout, cost, impact, facts"),
 ("tools/zidl/cpp.lua", "the generated C++: models.hpp, channels.hpp, <app>/io.hpp"),
 ("tools/zidl/util.lua", "helpers that the checker and the generators share"),
 ("tools/zidl/test_zidl.lua", "zidl's tests"),
 ("cmake/zidl.cmake", "finds or builds Lua 5.4; zc_idl_generate()"),
 ("## tests and examples; tests/direct/ mirrors the units", None),
 ("tests/direct/memory/test_layout.cpp", "layout, sizes and words pinned: shared memory must not change by accident"),
 ("tests/direct/common/test_intrusive_list.cpp", "the live-sample list"),
 ("tests/direct/communication/test_ring.cpp", "ring halves against a peer that writes garbage"),
 ("tests/direct/communication/test_ledger.cpp", "buffer ledger: one role per buffer"),
 ("tests/direct/communication/test_publisher.cpp", "delivery, accounting, loans, misuse, membership"),
 ("tests/direct/communication/test_latest.cpp", "latest delivery, threads, wake-ups"),
 ("tests/direct/control/test_membership.cpp", "slot phases, epochs and the join check, driven by hand"),
 ("tests/direct/control/test_lifecycle.cpp", "faults, stale incarnations, refusals"),
 ("tests/direct/posix/test_posix.cpp", "processes: read-only mappings, seals, pidfd recovery, sealed publishing"),
 ("tests/idl/test_idl.cpp", "zc::idl with the code zidl generates from tests/idl/spec"),
 ("examples/thread_pubsub.cpp", "threads: queue, latest, a hung subscriber and its successor"),
 ("examples/process_pubsub.cpp", "processes: a reader, a crasher and its successor, a vandal"),
 ("examples/idl/", "the IDL's example: a spec tree, and two programs built from it, lidar_driver and ground_filter"),
 ("examples/mvp/idl/", "the spec tree of the use cases typed, variable_size and mixed_integrity"),
 ("## benchmarks", None),
 ("bench/bench_direct.cpp", "in-process: cost per sample, slow subscribers"),
 ("bench/bench_ipc.cpp", "processes: streaming and ping-pong over TopicServer / TopicClient"),
 ("bench/run_pingpong_vs_iceoryx2.sh", "builds iceoryx2's benchmark and runs both side by side"),
 ("bench/bench_floor.cpp", "the hardware floor: one cache line passed between two cores"),
]
def file_row(p, d):
    # A file: its lines. A folder: the lines of every file in it, and how many files that is.
    path = ROOT / p
    if path.is_dir():
        files = [f for f in sorted(path.rglob("*")) if f.is_file() and not f.name.startswith(".")]
        n, d = sum(len(f.read_text().splitlines()) for f in files), f"{d} ({len(files)} files)"
    else:
        n = len(path.read_text().splitlines())
    return f"<tr><td><a href='{html.escape(href(p))}'><code>{p}</code></a></td><td class='num'>{n}</td><td>{html.escape(d)}</td></tr>"


FILES_TABLE = ("<table><tr><th>File (in zec_direct)</th><th class='num'>lines</th><th>Contents</th></tr>" +
               "".join(f"<tr><th colspan='3'>{html.escape(p[3:])}</th></tr>" if d is None else file_row(p, d)
                       for p, d in FILES) + "</table>")

DIRECT_TESTS = sum(len(re.findall(r"^ZT_TEST\(", f.read_text(), re.M))
                   for f in sorted((ROOT / "tests/direct").rglob("test_*.cpp")))
IDL_TESTS = sum(len(re.findall(r"^ZT_TEST\(", f.read_text(), re.M))
                for f in sorted((ROOT / "tests/idl").rglob("test_*.cpp")))
ZIDL_TESTS = len(re.findall(r"^(?:test|mistake)\(", (ROOT / "tools/zidl/test_zidl.lua").read_text(), re.M))
# Every test of zec_direct, in tests/ at any depth: the page may name no other.
TESTS = {name for f in sorted((ROOT / "tests").rglob("*.cpp"))
         for name in re.findall(r"^ZT_TEST\((\w+)\)", f.read_text(), re.M)}

VALUES = {
 "PP_ZC": f"{ZC:.0f}", "PP_ICE": f"{ICE:.0f}",
 "PP_ICE_TS": f"{pp['ice_ipc_threadsafe']['half_rtt_mean_ns']:.0f}",
 "ICE_X": f"{ICE / ZC:.1f}",
 "FLOOR": f"{FLOOR:.0f}", "FLOOR_X": f"{ZC / FLOOR:.1f}",
 "ICE_FLOOR_X": f"{ICE / FLOOR:.1f}",
 "PP_ITERS": f"{meta['iters']:,}".replace(",", " "), "PP_REPS": str(meta["reps"]),
 "SAT": f"{sat['zc']['rate_mmsg']:.2f}",
 "LATEST_AGE": LATEST_AGE, "QUEUE_AGE": QUEUE_AGE,
 "COST_Q": f"{COST_Q:.0f}", "COST_L": f"{COST_L:.0f}",
 "DIRECT_TESTS": str(DIRECT_TESTS), "IDL_TESTS": str(IDL_TESTS), "ZIDL_TESTS": str(ZIDL_TESTS),
 "FFI_COUNT": str(len(FFI)),
 "PERF_PINGPONG": PERF_PINGPONG, "PERF_ICE_SIZES": PERF_ICE_SIZES, **W_VALUES,
 "SIZE_REPS": str(sizes["reps"]), "PERF_RATES": PERF_RATES, "PERF_SAT": PERF_SAT, "PERF_SLOW": PERF_SLOW,
 "FFI_TABLE": FFI_TABLE, "FILES_TABLE": FILES_TABLE,
}

body = "".join((HERE / f).read_text() for f in ("content1.html", "content2.html", "content3.html"))
if "<!--BOOKKEEPING-->" not in body:
    sys.exit("marker <!--BOOKKEEPING--> missing in content1.html")
body = body.replace("<!--BOOKKEEPING-->", (HERE / "content_book.html").read_text())
for k, v in VALUES.items():
    body = body.replace("{{" + k + "}}", v)


def library_link(m):
    # {{HREF:path}} in the content: a link to a file or folder of zec_direct, which must exist.
    if not (ROOT / m.group(1)).exists():
        sys.exit(f"the content links to {m.group(1)}, which zec_direct does not have")
    return html.escape(href(m.group(1)))


body = re.sub(r"\{\{HREF:([\w./-]+)\}\}", library_link, body)
# A name of four or more words in <code> is a test, here and in the diagrams: it must be one that zec_direct has.
TEST_NAME = r"<code>([a-z0-9]+(?:_[a-z0-9]+){3,})</code>"
named = set(re.findall(TEST_NAME, body))
body = re.sub(TEST_NAME, lambda m: "<code>" + m.group(1).replace("_", "_<wbr>") + "</code>", body)
left = re.findall(r"\{\{\w+\}\}", body)
if left:
    sys.exit(f"unfilled placeholders: {left}")

refs = set()
for m in re.finditer(r'data-ref="([^"]+)"', body):
    refs.update(m.group(1).split())
models = (HERE / "models.js").read_text()
for m in re.finditer(r'code:\[([^\]]*)\]', models):
    refs.update(re.findall(r'"([\w-]+)"', m.group(1)))
known = {s[0] for s in SNIPPETS}
missing = sorted(refs - known)
if missing:
    sys.exit(f"snippets referenced but not defined: {missing}")
named |= set(re.findall(TEST_NAME, models))
untested = sorted(named - TESTS)
if untested:
    sys.exit(f"tests named but not in zec_direct's tests/: {untested}")
# The hazard badges of the diagrams (models.js) must name rows of the table, coloured as the table does (render.js).
table = {f[0]: f[1] for f in FFI}
unknown = sorted(set(re.findall(r'"(ZC-\d\d)"', models)) - table.keys())
if unknown:
    sys.exit(f"hazards referenced but not in the table: {unknown}")
if dict(re.findall(r'"(ZC-\d\d)":"(\w+)"', (HERE / "render.js").read_text())) != table:
    sys.exit("the severities in render.js (SEV) differ from the hazard table")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>zc::direct: zero-copy publish/subscribe, free from interference</title>
<style>
{(HERE / 'style.css').read_text()}</style>
</head>
<body>
{body}
{snippets_html()}
<script>
{(HERE / 'render.js').read_text()}</script>
<script>
{models}</script>
</body>
</html>
"""
if ARGS.check:
    if not OUT.exists() or OUT.read_text() != page:
        print("zc_direct.html is not current: run python3 src/gen.py", file=sys.stderr)
        sys.exit(1)
    sys.exit(0)
OUT.write_text(page)
print(f"wrote {OUT} ({len(page)} bytes, {len(SNIPPETS)} snippets, unused: {sorted(known - refs)})")
