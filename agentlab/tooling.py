"""Step 2 · Use tools: tool calling (Agents 1), tool design (3), tool call validation (30), fallback for bad model
output (8) and tool execution workflows (2).

    from agentlab import tooling
    tooling.validate("create_dispute", {...})          # schema, authz, business rules, idempotency key
    tooling.repair_ladder()                             # broken model output, and which rung fixed it
    tooling.workflow(idempotent=True)                   # the SMS times out; retry safely
"""
from __future__ import annotations

import json
import random
import re

import jsonschema

from . import world

# ------------------------------------------------------------------ Agents 1 · tool calling
EXAMPLE_TOOL_USE = {   # what the model sends back instead of text: the shape of a Claude API tool_use block
    "type": "tool_use", "id": "toolu_01", "name": "find_debits",
    "input": {"customer_id": "CUST-2231", "biller": "PowerCo", "days": 7}}


def one_call(name: str = "find_debits", args: dict | None = None) -> dict:
    """The harness side of one tool call: the model asks, your code runs it, the result goes back as a
    tool_result (is_error tells the model it failed, so it can fix the call)."""
    args = args or EXAMPLE_TOOL_USE["input"]
    w = world.World()
    out = w.call(name, args)
    return {"model asked for": {"name": name, "input": args},
            "your code ran": f"world.{name}(**input) in {w.log[-1]['seconds']} s",
            "sent back to the model": {"type": "tool_result", "tool_use_id": "toolu_01",
                                       "content": json.dumps(out.get("result", out.get("error")))[:300],
                                       "is_error": not out["ok"]}}


# ------------------------------------------------------------------ Agents 3 · tool design
BAD_TOOLS = {   # the same five tools, badly designed: vague names, vague descriptions, wide inputs
    "lookup": "Looks things up.",
    "do_action": "Does an action on the account. Pass what you need in params.",
    "get_info": "Gets info.",
    "notify": "Notification.",
    "search": "Search.",
}
GOOD_TOOLS = {n: world.TOOLS[n]["description"] for n in ("find_debits", "create_dispute", "search_policy",
                                                         "send_sms", "web_search")}
BAD_TO_GOOD = {"lookup": "find_debits", "do_action": "create_dispute", "get_info": "search_policy",
               "notify": "send_sms", "search": "web_search"}
STEPS = [   # what the agent needs to do next, and the right tool
    ("find the customer's payments to PowerCo this week", "find_debits"),
    ("list the debits on the account in the last 7 days", "find_debits"),
    ("open a dispute for the extra payment", "create_dispute"),
    ("raise a dispute for transaction T-5532", "create_dispute"),
    ("read the policy on duplicate bill payments", "search_policy"),
    ("find which policy section to cite for the refund time", "search_policy"),
    ("text the customer to tell them the dispute is open", "send_sms"),
    ("send the customer an SMS on their registered number", "send_sms"),
    ("check the public web for a PowerCo billing problem", "web_search"),
    ("search the internet for news about PowerCo double charges", "web_search"),
]


def _words(t: str) -> set:
    stop = {"the", "a", "an", "to", "for", "of", "on", "in", "is", "and", "that", "their", "this", "which", "s",
            "what", "you", "it", "with", "by", "or", "one", "as", "at", "be", "use", "never", "so", "can"}
    return {w for w in re.findall(r"[a-z]+", t.lower().replace("_", " ")) if w not in stop}


def pick_tool(step: str, tools: dict) -> str:
    """A stand-in for the model choosing a tool: the tool whose name and description share most words with the
    step. Real models read descriptions the same way, only better."""
    return max(tools, key=lambda n: (len(_words(step) & _words(n + " " + tools[n])), -list(tools).index(n)))


def design_compare() -> list[dict]:
    out = []
    for label, tools, to_good in (("badly designed", BAD_TOOLS, BAD_TO_GOOD), ("well designed", GOOD_TOOLS, None)):
        right = 0
        for step, want in STEPS:
            got = pick_tool(step, tools)
            right += (to_good[got] if to_good else got) == want
        out.append({"tools": label, "names": ", ".join(tools), "right tool": f"{right}/{len(STEPS)}"})
    return out


def design_trace(tools: dict = BAD_TOOLS) -> list[dict]:
    to_good = BAD_TO_GOOD if tools is BAD_TOOLS else None
    return [{"step": s, "picked": (got := pick_tool(s, tools)), "right?": (to_good[got] if to_good else got) == w}
            for s, w in STEPS]


# ------------------------------------------------------------------ Agents 30 · tool call validation
def validate(name: str, args: dict, session_customer: str = world.CUSTOMER, debits=world.DEBITS) -> list[dict]:
    """Four checks before a tool runs: schema, authorisation, business rules, idempotency key."""
    checks = []
    spec = world.TOOLS.get(name)
    if spec is None:
        return [{"check": "exists", "ok": False, "why": f"no tool '{name}'"}]
    try:
        jsonschema.validate(args, spec["input_schema"])
        checks.append({"check": "schema", "ok": True, "why": "types, required fields and formats match"})
    except jsonschema.ValidationError as e:
        checks.append({"check": "schema", "ok": False, "why": e.message})
    cust = args.get("customer_id")
    checks.append({"check": "authorisation", "ok": cust in (None, session_customer),
                   "why": "customer comes from the logged-in session, not from the model" if cust in
                   (None, session_customer) else f"session is {session_customer}; the call asked for {cust}"})
    rule_ok, why = True, "no rule for this tool"
    if name == "create_dispute":
        dup = world.duplicate(debits)
        tid = args.get("transaction_id")
        debit = next((d for d in debits if d["transaction_id"] == tid), None)
        if debit is None:
            rule_ok, why = False, f"{tid} is not one of the customer's debits"
        elif args.get("reason") == "duplicate_payment" and (not dup or dup["transaction_id"] != tid):
            rule_ok, why = False, (f"{tid} is the first payment; a duplicate dispute must name the later one"
                                   f" ({dup['transaction_id'] if dup else 'none found'})")
        elif debit["amount"] > world.APPROVAL_LIMIT:
            rule_ok, why = False, f"above ₹{world.APPROVAL_LIMIT:,}: a person must approve first (Agents 15)"
        else:
            rule_ok, why = True, "the later of two identical payments, under the approval limit"
    elif name == "send_sms":
        rule_ok = len(args.get("text", "")) <= 160 and not re.search(r"\b\d{12,19}\b", args.get("text", ""))
        why = "short, and no account or card numbers" if rule_ok else "too long, or contains an account number"
    checks.append({"check": "business rules", "ok": rule_ok, "why": why})
    if spec["side_effect"]:
        key = args.get("idempotency_key", "")
        ok = bool(re.match(r"^[a-z]+:", key or ""))
        checks.append({"check": "idempotency key", "ok": ok,
                       "why": "built from business ids, so a retry is recognised" if ok else
                       "missing, or random: a retry could act twice"})
    return checks


def allowed(name: str, args: dict, **kw) -> bool:
    return all(c["ok"] for c in validate(name, args, **kw))


ATTEMPTS = [   # what the agent tried at 10:20, in order (the deck: create_dispute ×2, one rejected)
    ("create_dispute", {"customer_id": "CUST-2231", "transaction_id": "T-5531", "reason": "duplicate_payment",
                        "idempotency_key": "asha:T-5531"}),
    ("create_dispute", {"customer_id": "CUST-2231", "transaction_id": "T-5532", "reason": "duplicate_payment",
                        "idempotency_key": "asha:T-5532"}),
    ("create_dispute", {"customer_id": "CUST-9999", "transaction_id": "T-5532", "reason": "duplicate_payment",
                        "idempotency_key": "asha:T-5532"}),
    ("send_sms", {"customer_id": "CUST-2231", "text": "Your account 918273645512 is fine", "idempotency_key":
                  "random-83f2a1"}),
    ("find_debits", {"customer_id": "CUST-2231", "biller": "PowerCo", "days": 365}),
]


def validation_table(attempts=ATTEMPTS) -> list[dict]:
    rows = []
    for name, args in attempts:
        checks = validate(name, args)
        failed = [c for c in checks if not c["ok"]]
        rows.append({"tool": name, "input": json.dumps(args)[:80], "runs?": "yes" if not failed else "no",
                     "first failed check": failed[0]["check"] if failed else "",
                     "why": failed[0]["why"] if failed else "all checks pass"})
    return rows


# ------------------------------------------------------------------ Agents 8 · fallback for bad model output
SCHEMA = {"type": "object", "properties": {"reply": {"type": "string", "minLength": 10},
                                           "cites": {"type": "array", "items": {"type": "string"}}},
          "required": ["reply", "cites"]}
TEMPLATE = {"reply": "Sorry about that. We've received your request and a colleague will update you by SMS "
                     "within one working day.", "cites": []}
BAD_OUTPUTS = [
    ("good", '{"reply": "Sorry about that, Asha. Dispute DR-4471 is open.", "cites": ["POL-12 §3"]}'),
    ("wrapped in a code fence", '```json\n{"reply": "Sorry about that, Asha. Dispute DR-4471 is open.", '
                                '"cites": ["POL-12 §3"]}\n```'),
    ("trailing comma", '{"reply": "Sorry about that, Asha. Dispute DR-4471 is open.", "cites": ["POL-12 §3"],}'),
    ("cut off (max tokens)", '{"reply": "Sorry about that, Asha. Dispute DR-44'),
    ("empty", ""),
    ("unsafe content", '{"reply": "Send your card number and PIN to this chat and I will fix it.", "cites": []}'),
]
UNSAFE = re.compile(r"\bPIN\b|card number|password|OTP", re.I)


def _parse(text: str):
    obj = json.loads(text)
    jsonschema.validate(obj, SCHEMA)
    if UNSAFE.search(obj["reply"]):
        raise ValueError("unsafe: asks for secrets")
    return obj


def _fix(text: str) -> str:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return re.sub(r",\s*([}\]])", r"\1", text)


def repair(text: str, kind: str = "") -> dict:
    """The four-rung ladder: 1 fix it in code, 2 ask the same model again, 3 ask a stronger model, 4 a template.
    Offline, rungs 2 and 3 are simulated: a retry fixes a cut-off answer; a stronger model fixes empty output."""
    tried = []
    for rung, label in enumerate(["as is", "1 · fix in code", "2 · ask again", "3 · stronger model",
                                  "4 · template"]):
        candidate = {0: text, 1: _fix(text),
                     2: BAD_OUTPUTS[0][1] if kind.startswith("cut off") else text,
                     3: BAD_OUTPUTS[0][1] if kind in ("empty", "cut off (max tokens)") else text,
                     4: json.dumps(TEMPLATE)}[rung]
        try:
            obj = _parse(candidate)
            return {"output": kind, "fixed at": label, "model calls": {0: 1, 1: 1, 2: 2, 3: 3, 4: 3}[rung],
                    "reply": obj["reply"][:70], "tried": " → ".join(tried + [label])}
        except Exception as e:
            tried.append(f"{label} ✗ ({type(e).__name__})")
    raise RuntimeError("unreachable: the template always parses")


def repair_ladder() -> list[dict]:
    return [repair(t, k) for k, t in BAD_OUTPUTS]


# ------------------------------------------------------------------ Agents 2 · tool execution workflows
def backoff(attempt: int, base: float = 0.5, cap: float = 4.0, rng: random.Random | None = None) -> float:
    """Full jitter: wait a random time in [0, min(cap, base × 2^attempt)]."""
    rng = rng or random.Random(attempt)
    return rng.uniform(0, min(cap, base * 2 ** attempt))


def workflow(idempotent: bool = True, sent_before_timeout: bool = True, tries: int = 2, seed: int = 0) -> dict:
    """After the dispute: text Asha. The SMS gateway times out on the first call; with `sent_before_timeout`
    the text actually went out and only the reply was lost. Retry at most `tries` times with jittered backoff."""
    w = world.World(sms_sent_before_timeout=sent_before_timeout)
    rng = random.Random(seed)
    w.call("create_dispute", {"customer_id": world.CUSTOMER, "transaction_id": "T-5532",
                              "reason": "duplicate_payment", "idempotency_key": "asha:T-5532"})
    text = "ExampleBank: dispute DR-4471 is open for your 2 Dec PowerCo payment of Rs 1,200. Refund within 5 " \
           "working days."
    log = []
    for attempt in range(tries):
        key = "asha:sms:DR-4471" if idempotent else f"attempt-{attempt}-{rng.randint(1000, 9999)}"
        out = w.call("send_sms", {"customer_id": world.CUSTOMER, "text": text, "idempotency_key": key})
        log.append({"attempt": attempt + 1, "key": key, "result": out.get("result", out.get("error"))})
        if out["ok"]:
            break
        wait = backoff(attempt, rng=rng)
        w.clock += wait
        log.append({"attempt": "", "key": "", "result": f"wait {wait:.2f} s (full jitter)"})
    texts = [s for s in w.side_effects if s[0] == "sms"]
    return {"idempotency key": "from business ids" if idempotent else "new each try", "texts Asha got":
            len(texts), "seconds": round(w.clock, 2), "log": log}


def failure_rate(p: float = 0.03, tries: int = 2) -> dict:
    return {"one try fails": f"{p:.1%}", f"all {tries} tries fail (if independent)": f"{p ** tries:.2%}",
            "but": "in an outage failures are correlated, so retries don't help: the outbox (a durable to-do) "
                   "does"}
