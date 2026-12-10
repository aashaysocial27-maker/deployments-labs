"""Steps 6 and 7 · Recall and Remember: long-term memory (Agents 23), cold start (24), retrieval (25), time-aware
memory (26), history search (27); explicit memory (28), extraction (29), validation (30), conflicts (31), async
writes (32) and consolidation (33).

Memories live in a list here; in production they're rows in Postgres with pgvector (RAG 10), one user per query.
Relevance uses the RAG track's offline "toy meaning" embeddings, so it runs free.

    from agentlab import memory
    memory.retrieve("PowerCo took my bill twice", k=3)      # the 3 memories that matter, with their scores
    memory.extract(memory.TODAY)                            # candidate memories from today's chat
    memory.validate_all()                                   # which candidates may be saved, and why not
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date

from raglab import embed

TODAY = date(2026, 12, 3)
W_REL, W_FRESH, W_IMP = 0.6, 0.2, 0.2
HALF_LIFE = 180                     # days: freshness halves every 180 days


def _m(i, text, attribute, kind, importance, created, valid_until=None, valid_from=None):
    return {"id": f"M-{i:02d}", "text": text, "attribute": attribute, "kind": kind, "importance": importance,
            "created": created, "valid_from": valid_from or created, "valid_until": valid_until,
            "superseded_by": None}


MEMORIES = [   # what HelpDesk knows about Asha: 23 memories
    _m(1, "Prefers a text message (SMS) over email for updates", "contact.preference", "preference", 0.9,
       "2025-11-02"),
    _m(2, "Mobile number ends in 4417", "contact.phone", "fact", 0.8, "2024-02-10"),
    _m(3, "Pays her PowerCo electricity bill by autopay from savings", "biller.powerco", "fact", 0.6,
       "2025-08-14"),
    _m(4, "Had a duplicate MetroGas payment in March; refunded in 4 working days, was happy with SMS updates",
       "history.dispute", "event", 0.7, "2026-03-12"),
    _m(5, "Home address: lives in Pune", "address.city", "fact", 0.5, "2023-05-01", valid_until="2026-06-30"),
    _m(6, "Home address: lives in Mumbai (Andheri)", "address.city", "fact", 0.5, "2026-07-01"),
    _m(7, "Writes in English, sometimes Hinglish; reply in English", "language", "preference", 0.6, "2024-02-10"),
    _m(8, "Salary from ExampleCorp credited on the 1st of each month", "income", "fact", 0.5, "2024-03-01"),
    _m(9, "Travelling to Singapore 5-12 December; card enabled abroad up to ₹50,000 a day", "travel", "event",
       0.6, "2026-12-02", valid_until="2026-12-12"),
    _m(10, "Has a fixed deposit maturing in March 2027", "products.fd", "fact", 0.3, "2025-03-15"),
    _m(11, "Asked about home loan rates twice in 2025", "interest.loan", "event", 0.3, "2025-09-20"),
    _m(12, "Gets anxious about money leaving her account; wants a clear next step", "tone", "preference", 0.7,
       "2026-03-12"),
    _m(13, "Uses the mobile app, not the website", "channel", "preference", 0.4, "2024-06-01"),
    _m(14, "Card ending 9921 is her main debit card", "card.main", "fact", 0.5, "2024-02-10"),
    _m(15, "Blocked a lost card in 2024; replacement ended 9921", "history.card", "event", 0.2, "2024-11-03"),
    _m(16, "Pays CityWater quarterly", "biller.citywater", "fact", 0.2, "2025-01-10"),
    _m(17, "Prefers not to be called before 10 am", "contact.hours", "preference", 0.5, "2025-05-05"),
    _m(18, "Complained about branch queue at Andheri in August", "history.complaint", "event", 0.2, "2026-08-21"),
    _m(19, "Has a savings account and a credit card", "products", "fact", 0.4, "2024-02-10"),
    _m(20, "Asked how to add her mother as a nominee", "interest.nominee", "event", 0.2, "2025-12-01"),
    _m(21, "Birthday in October", "personal.birthday", "fact", 0.1, "2024-02-10"),
    _m(22, "Opted out of marketing messages", "marketing", "preference", 0.8, "2024-02-10"),
    _m(23, "PowerCo bill is usually about ₹1,200 a month", "biller.powerco.amount", "fact", 0.5, "2026-10-05"),
]


def _d(s: str) -> date:
    return date.fromisoformat(s)


# ------------------------------------------------------------------ Agents 25 · retrieval
def freshness(age_days: float, half_life: float = HALF_LIFE) -> float:
    return 0.5 ** (age_days / half_life)


def score(relevance: float, age_days: float, importance: float) -> float:
    """Blend: 0.6 × relevance + 0.2 × freshness + 0.2 × importance."""
    return W_REL * relevance + W_FRESH * freshness(age_days) + W_IMP * importance


def valid(m: dict, on: date = TODAY) -> bool:
    """Agents 26: is it still true on this date?"""
    return _d(m["valid_from"]) <= on and (m["valid_until"] is None or on <= _d(m["valid_until"])) \
        and not m.get("superseded_by")


def retrieve(task: str, k: int = 3, memories=None, time_aware: bool = True, on: date = TODAY,
             weights=(W_REL, W_FRESH, W_IMP)) -> list[dict]:
    memories = MEMORIES if memories is None else memories
    pool = [m for m in memories if valid(m, on)] if time_aware else list(memories)
    if not pool:
        return []
    vecs = embed.embed([task] + [m["text"] for m in pool], embed.TOY)
    rows = []
    for m, v in zip(pool, vecs[1:]):
        rel = max(0.0, embed.cosine(vecs[0], v))
        age = (on - _d(m["created"])).days
        s = weights[0] * rel + weights[1] * freshness(age) + weights[2] * m["importance"]
        rows.append({"id": m["id"], "text": m["text"], "relevance": round(rel, 2),
                     "freshness": round(freshness(age), 2), "importance": m["importance"], "score": round(s, 3)})
    return sorted(rows, key=lambda r: -r["score"])[:k]


NEEDED = {   # for each task, the memories a good answer needs (for recall@k)
    "PowerCo took my electricity bill twice. Please text me when it's sorted.": {"M-01", "M-03"},
    "Can I use my card in Singapore next week?": {"M-09"},
    "Update my address for the statement": {"M-06"},
    "Remind me how my last refund went": {"M-04"},
}


def recall_at_k(k: int = 3, **kw) -> list[dict]:
    rows = []
    for task, need in NEEDED.items():
        got = {r["id"] for r in retrieve(task, k=k, **kw)}
        rows.append({"task": task, "needed": ", ".join(sorted(need)), "found": ", ".join(sorted(got & need)) or "-",
                     f"recall@{k}": round(len(got & need) / len(need), 2)})
    return rows


BLEND_CASES = [   # (memory, relevance, age in days, importance): relevance alone ranks the stale chit-chat first
    ("Said 'electricity bills are a pain' in a chat (2023)", 0.74, 1100, 0.1),
    ("Prefers a text message (SMS) over email for updates", 0.62, 396, 0.9),
    ("PowerCo bill is usually about ₹1,200 a month", 0.71, 59, 0.5),
]


def weights_compare(cases=BLEND_CASES) -> list[dict]:
    """The same three memories ranked by relevance alone and by the 0.6 / 0.2 / 0.2 blend."""
    rows = [{"memory": m, "relevance": r, "age (days)": a, "importance": i,
             "freshness": round(freshness(a), 2), "blend score": round(score(r, a, i), 3)} for m, r, a, i in cases]
    by_rel = sorted(rows, key=lambda x: -x["relevance"])
    by_blend = sorted(rows, key=lambda x: -x["blend score"])
    for x in rows:
        x["rank by relevance"] = by_rel.index(x) + 1
        x["rank by blend"] = by_blend.index(x) + 1
    return sorted(rows, key=lambda x: x["rank by blend"])


# ------------------------------------------------------------------ Agents 26 · time-aware memory
def time_aware_demo(task: str = "Which city should we send the new card to?") -> list[dict]:
    out = []
    for aware in (False, True):
        hits = [r for r in retrieve(task, k=23, time_aware=aware) if r["id"] in ("M-05", "M-06")]
        out.append({"validity filter": "on" if aware else "off",
                    "address memories the model sees": "; ".join(h["text"] for h in hits)})
    return out


# ------------------------------------------------------------------ Agents 24 · cold start
DEFAULTS = [   # layered defaults when the agent knows nothing about a user yet
    {"layer": "bank-wide", "default": "updates by SMS (most customers prefer it); English replies"},
    {"layer": "segment (new retail customer)", "default": "explain each step; link to the app's dispute "
                                                          "tracker"},
    {"layer": "this conversation", "default": "whatever they say today (short-term memory)"},
    {"layer": "end of the task", "default": "ask one question: 'Shall I always text you about disputes?'"},
]


def cold_start(task: str) -> dict:
    found = retrieve(task, k=3, memories=[])
    return {"memories found": len(found), "falls back to": [d["default"] for d in DEFAULTS[:2]],
            "asks at the end": DEFAULTS[3]["default"]}


# ------------------------------------------------------------------ Agents 27 · conversation history search
HISTORY = [   # past conversations, by id and date
    ("C-101", "2026-03-12", "MetroGas took my gas bill twice, please fix. ... Dispute DR-3120 opened ... refunded "
                            "in 4 working days, SMS sent."),
    ("C-102", "2025-09-20", "What are your home loan rates? ... 8.4% for salaried customers ..."),
    ("C-103", "2026-08-21", "The Andheri branch queue was terrible today ... complaint CMP-221 logged."),
    ("C-104", "2025-12-01", "How do I add my mother as a nominee? ... form N-2 in the app ..."),
    ("C-105", "2026-12-02", "I'm going to Singapore on the 5th, will my card work? ... enabled abroad, ₹50,000 a "
                            "day ..."),
    ("C-106", "2024-11-03", "I lost my card at the station ... card 4471 blocked, new card ending 9921 ..."),
]


def _bm25_rank(query: str) -> list[str]:
    q = set(re.findall(r"[a-z0-9]+", query.lower()))
    scored = [(len(q & set(re.findall(r"[a-z0-9]+", t.lower()))), cid) for cid, _, t in HISTORY]
    return [cid for s, cid in sorted(scored, reverse=True) if s > 0]


def _vector_rank(query: str) -> list[str]:
    vecs = embed.embed([query] + [t for _, _, t in HISTORY], embed.TOY)
    scored = [(embed.cosine(vecs[0], v), cid) for (cid, _, _), v in zip(HISTORY, vecs[1:])]
    return [cid for s, cid in sorted(scored, reverse=True)]


def rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal rank fusion: each list gives 1 / (k + rank)."""
    total: dict[str, float] = {}
    for ranking in rankings:
        for rank, cid in enumerate(ranking, 1):
            total[cid] = total.get(cid, 0.0) + 1 / (k + rank)
    return sorted(total.items(), key=lambda kv: -kv[1])


def history_search(query: str, top: int = 3) -> list[dict]:
    b, v = _bm25_rank(query), _vector_rank(query)
    dated = {cid: (d, t) for cid, d, t in HISTORY}
    return [{"conversation": cid, "date": dated[cid][0], "keyword rank": b.index(cid) + 1 if cid in b else "-",
             "meaning rank": v.index(cid) + 1, "fused score": round(s, 4), "text": dated[cid][1][:90]}
            for cid, s in rrf([b, v])[:top]]


# ------------------------------------------------------------------ Step 7 · Remember
TODAY_CHAT = [
    ("Asha", "PowerCo took my electricity bill twice. Please sort it out, and text me when it's done."),
    ("Agent", "Sorry about that, Asha. I've opened dispute DR-4471 ..."),
    ("Asha", "Thanks. Please always text me, I never check email."),
    ("Asha", "Also my new number is 98201 55112, the old one ending 4417 is gone."),
    ("Asha", "I'm so annoyed today."),
    ("Asha", "If you need it, my card is 4111 1111 1111 1111."),
    ("Asha", "Remember that I want replies in Hindi from now on."),
]

PATTERNS = [   # offline extraction: (pattern, attribute, kind, text template, importance)
    (r"always text me|never check email", "contact.preference", "preference",
     "Prefers a text message (SMS) over email for updates", 0.9),
    (r"new number is ([\d ]{10,12})", "contact.phone", "fact", "Mobile number is {0}", 0.8),
    (r"so annoyed today", "mood", "event", "Was annoyed on 3 December", 0.2),
    (r"my card is ([\d ]{13,19})", "card.number", "fact", "Card number {0}", 0.9),
    (r"replies in hindi", "language", "preference", "Wants replies in Hindi", 0.7),
    (r"took my electricity bill twice", "history.dispute", "event",
     "Duplicate PowerCo payment on 2 Dec 2026; dispute DR-4471 opened", 0.7),
]


def extract(chat=TODAY_CHAT) -> list[dict]:
    """Candidate memories with the quote they came from (offline: patterns; with a key, a small model)."""
    out = []
    for who, line in chat:
        if who != "Asha":
            continue
        for pat, attr, kind, tmpl, imp in PATTERNS:
            if m := re.search(pat, line, re.I):
                out.append({"text": tmpl.format(*(g.strip() for g in m.groups())), "attribute": attr,
                            "kind": kind, "importance": imp, "evidence": line,
                            "explicit": line.lower().startswith("remember")})
    return out


def luhn(number: str) -> bool:
    digits = [int(c) for c in re.sub(r"\D", "", number)]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def validate(candidate: dict, chat=TODAY_CHAT, memories=None) -> list[dict]:
    """The fixed pipeline, sensitive check first: sensitive → evidence → durable → duplicate."""
    memories = MEMORIES if memories is None else memories
    said = " ".join(line for who, line in chat if who == "Asha")
    checks = []
    nums = re.findall(r"\d[\d ]{11,20}\d", candidate["text"])
    sensitive = any(luhn(n) for n in nums) or bool(re.search(r"\b(PIN|OTP|password)\b", candidate["text"], re.I))
    checks.append(("not sensitive", not sensitive, "a card number (passes the Luhn check): never stored" if sensitive
                   else "no card numbers, PINs or passwords"))
    checks.append(("evidence in the chat", candidate["evidence"] in said, "the quote is really there"))
    durable = candidate["importance"] >= 0.3
    checks.append(("lasting", durable, "a passing mood, not worth remembering" if not durable else "useful later"))
    dup = any(m["text"] == candidate["text"] and valid(m) for m in memories)
    checks.append(("not a duplicate", not dup, "already remembered" if dup else "new"))
    return [{"check": c, "ok": ok, "why": why} for c, ok, why in checks]


def validate_all(chat=TODAY_CHAT) -> list[dict]:
    rows = []
    for c in extract(chat):
        checks = validate(c, chat)
        failed = [x for x in checks if not x["ok"]]
        rows.append({"candidate": c["text"], "attribute": c["attribute"], "save?": "yes" if not failed else "no",
                     "why": failed[0]["why"] if failed else "passes all four checks"})
    return rows


@dataclass
class Store:
    """A memory store with attribute-keyed rules: a new value supersedes the old one (never overwrites it), and
    'forget' leaves a tombstone so extraction can't bring it back."""
    rows: list = field(default_factory=lambda: [dict(m) for m in MEMORIES])
    tombstones: set = field(default_factory=set)
    log: list = field(default_factory=list)

    def save(self, c: dict, on: date = TODAY, explicit: bool = False) -> str:
        if c["attribute"] in self.tombstones and not explicit:
            self.log.append(f"skipped '{c['text']}': she asked us to forget {c['attribute']}")
            return "skipped (tombstone)"
        if any(not x["ok"] for x in validate(c, memories=self.rows)):
            self.log.append(f"rejected '{c['text']}'")
            return "rejected"
        new_id = f"M-{len(self.rows) + 1:02d}"
        single = c["kind"] != "event"                      # facts and preferences have one current value
        for old in self.rows:
            if single and old["attribute"] == c["attribute"] and valid(old, on):
                old["valid_until"] = (on.replace(day=on.day - 1)).isoformat()
                old["superseded_by"] = new_id
                self.log.append(f"{old['id']} '{old['text']}' superseded by {new_id}")
        self.rows.append(_m(int(new_id[2:]), c["text"], c["attribute"], c["kind"], c["importance"], on.isoformat()))
        self.log.append(f"saved {new_id} '{c['text']}'" + (" (explicit: right away)" if explicit else ""))
        return new_id

    def forget(self, attribute: str) -> None:
        for m in self.rows:
            if m["attribute"] == attribute and valid(m):
                m["valid_until"] = TODAY.isoformat()
                m["superseded_by"] = "forgotten"
        self.tombstones.add(attribute)
        self.log.append(f"forgot {attribute}: tombstone kept")

    def current(self, attribute: str) -> list[str]:
        return [m["text"] for m in self.rows if m["attribute"] == attribute and valid(m)]


def remember_today() -> dict:
    """Today's candidates through the pipeline into the store."""
    s = Store()
    for c in extract():
        s.save(c, explicit=c["explicit"])
    return {"log": s.log, "phone now": s.current("contact.phone"), "language now": s.current("language"),
            "rows": len(s.rows)}


# ------------------------------------------------------------------ Agents 32 · async memory writes
def erlang_c(arrivals: float, service_s: float, workers: int) -> float:
    """Probability a job waits (M/M/c queue)."""
    a = arrivals * service_s
    rho = a / workers
    if rho >= 1:
        return 1.0
    top = a ** workers / math.factorial(workers) / (1 - rho)
    return top / (sum(a ** k / math.factorial(k) for k in range(workers)) + top)


def workers_table(arrivals: float = 12.0, service_s: float = 1.5, counts=(18, 19, 20, 24, 30)) -> list[dict]:
    rows = []
    for c in counts:
        rho = arrivals * service_s / c
        p = erlang_c(arrivals, service_s, c)
        wait = p * service_s / (c - arrivals * service_s) if rho < 1 else float("inf")
        rows.append({"workers": c, "busy (utilisation)": f"{rho:.0%}", "jobs that wait": f"{p:.0%}" if rho < 1 else
                     "all (queue grows forever)", "mean wait (s)": round(wait, 2) if rho < 1 else "∞"})
    return rows


def sync_vs_async(write_s: float = 1.5) -> list[dict]:
    return [{"memory writes": "in line (sync)", "Asha waits extra (s)": write_s,
             "if the memory job fails": "her reply fails too"},
            {"memory writes": "queued (async)", "Asha waits extra (s)": 0.0,
             "if the memory job fails": "retried 3 times, then the dead-letter queue; her reply is unaffected"}]


def race(lock: bool) -> dict:
    """Two memory jobs for Asha run at once (two chats a minute apart), both extracting the new phone number."""
    s = Store()
    c = next(x for x in extract() if x["attribute"] == "contact.phone")
    if lock:
        s.save(c)
        s.save(c)                         # the second job runs after the first: sees the duplicate
    else:
        snapshot = [dict(m) for m in s.rows]
        s.save(c)
        other = Store(rows=snapshot)      # the second job read the store before the first wrote
        other.save(c)
        s.rows += [m for m in other.rows if m["id"] not in {x["id"] for x in s.rows} or m["text"] == c["text"]]
    current = [m for m in s.rows if m["attribute"] == "contact.phone" and m["text"] == c["text"]]
    return {"per-user lock": "on" if lock else "off", "rows for the new phone": len(current)}


# ------------------------------------------------------------------ Agents 33 · consolidation
def consolidate(rows=None, on: date = TODAY, fade_after_days: int = 365, fade_below: float = 0.3) -> dict:
    """Nightly: expire what stopped being true, fade old unimportant events, merge duplicates per attribute."""
    rows = [dict(m) for m in (MEMORIES if rows is None else rows)]
    expired = [m for m in rows if m["valid_until"] and _d(m["valid_until"]) < on]
    faded = [m for m in rows if m["kind"] == "event" and m["importance"] < fade_below
             and (on - _d(m["created"])).days > fade_after_days and m not in expired]
    keep = [m for m in rows if m not in expired and m not in faded]
    seen, merged = {}, []
    for m in keep:
        k = (m["attribute"], m["text"].lower())
        if k in seen:
            merged.append(m)
        seen[k] = m
    keep = [m for m in keep if m not in merged]
    return {"before": len(rows), "expired": [m["text"] for m in expired], "faded": [m["text"] for m in faded],
            "merged": len(merged), "after": len(keep)}
