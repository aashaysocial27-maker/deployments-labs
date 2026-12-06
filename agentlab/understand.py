"""Step 1 · Understand: intent classification (Agents 7) and skipping the LLM when code can answer (Agents 29).

The offline classifier is a fixed rule (keyword evidence per intent, turned into probabilities with a softmax), not
a trained model. It is deliberately over-confident before calibration, as trained classifiers often are, so the
calibration step has something to fix.

    from agentlab import understand
    understand.classify("PowerCo took my electricity bill twice")      # intent, confidence, band, route
    understand.daily_cost()                                            # routed vs everything to the agent
"""
from __future__ import annotations

import math
import re

INTENTS = {
    "dispute.duplicate": ["twice", "double", "duplicate", "charged two", "took my", "two times", "again"],
    "dispute.not_received": ["never arrived", "not received", "didn't get", "did not get", "never came"],
    "refund.status": ["refund status", "where is my refund", "refund yet", "when will i get my refund",
                      "refund", "still waiting"],
    "balance.check": ["balance", "how much money", "how much is in"],
    "card.block": ["lost my card", "stolen", "block my card", "block card", "lost card", "block"],
    "faq.opening_hours": ["open", "opening", "timings", "hours", "close"],
    "statement.request": ["statement", "mini statement", "transactions list"],
    "complaint": ["complain", "terrible", "angry", "useless", "worst"],
    "other": [],
}
PATH = {"balance.check": "code", "card.block": "code", "statement.request": "code",
        "faq.opening_hours": "single", "refund.status": "single", "complaint": "single",
        "dispute.duplicate": "agent", "dispute.not_received": "agent", "other": "agent"}
ACT, CONFIRM = 0.85, 0.60
RAW_T, CALIBRATED_T = 0.10, 0.35        # softmax temperatures: raw is over-confident; calibrated = fit_temperature()


def _evidence(text: str) -> dict:
    t = text.lower()
    ev = {k: sum(1.0 for w in ws if w in t) for k, ws in INTENTS.items()}
    if re.search(r"\b(bill|payment|paid|debit|charged)\b", t):
        for k in ("dispute.duplicate", "dispute.not_received", "refund.status"):
            ev[k] += 0.5
    ev["other"] = 0.6                       # a fixed bar every real intent must beat
    return ev


def probabilities(text: str, temperature: float = CALIBRATED_T) -> dict:
    ev = _evidence(text)
    z = {k: math.exp(3 * v / temperature) for k, v in ev.items()}
    s = sum(z.values())
    return dict(sorted(((k, v / s) for k, v in z.items()), key=lambda kv: -kv[1]))


def band(confidence: float, act: float = ACT, confirm: float = CONFIRM) -> str:
    return "act" if confidence >= act else "confirm" if confidence >= confirm else "ask"


def classify(text: str, temperature: float = CALIBRATED_T) -> dict:
    p = probabilities(text, temperature)
    intent, conf = next(iter(p.items()))
    conf = min(conf, 0.99)                  # never claim certainty
    b = band(conf)
    route = {"act": PATH[intent], "confirm": "confirm, then " + PATH[intent], "ask": "ask one question"}[b]
    return {"message": text, "intent": intent, "confidence": round(conf, 2), "band": b, "route": route,
            "runner-up": list(p)[1], "slots": slots(text)}


def slots(text: str) -> dict:
    out = {}
    if m := re.search(r"\b(PowerCo|MetroGas|CityWater)\b", text, re.I):
        out["biller"] = m.group(1)
    if m := re.search(r"₹\s?([\d,]+)", text):
        out["amount"] = int(m.group(1).replace(",", ""))
    return out


# 40 labelled messages: the offline test set for the classifier
TEST = [
    ("PowerCo took my electricity bill twice. Please sort it out", "dispute.duplicate"),
    ("I was charged twice for my electricity bill", "dispute.duplicate"),
    ("double payment to CityWater this month", "dispute.duplicate"),
    ("you took the gas bill two times", "dispute.duplicate"),
    ("duplicate debit on my account for the same bill", "dispute.duplicate"),
    ("my phone bill went out again, I already paid it", "dispute.duplicate"),
    ("the shoes I paid for never arrived", "dispute.not_received"),
    ("paid online but the parcel was not received", "dispute.not_received"),
    ("I didn't get the concert tickets I paid for", "dispute.not_received"),
    ("order never came and the money is gone", "dispute.not_received"),
    ("where is my refund", "refund.status"),
    ("still waiting for the refund from last week", "refund.status"),
    ("when will i get my refund for the cancelled flight", "refund.status"),
    ("refund status please", "refund.status"),
    ("what's my balance", "balance.check"),
    ("how much money do I have", "balance.check"),
    ("balance in savings?", "balance.check"),
    ("how much is in my account right now", "balance.check"),
    ("I lost my card", "card.block"),
    ("my card was stolen at the station", "card.block"),
    ("block my card please", "card.block"),
    ("lost card, help", "card.block"),
    ("what time does the Andheri branch open", "faq.opening_hours"),
    ("branch timings on Saturday?", "faq.opening_hours"),
    ("are you open on Sunday", "faq.opening_hours"),
    ("when does the Bandra branch close", "faq.opening_hours"),
    ("send me a statement for November", "statement.request"),
    ("I need a mini statement", "statement.request"),
    ("can I get my transactions list for the visa application", "statement.request"),
    ("this app is useless", "complaint"),
    ("worst service ever, I want to complain", "complaint"),
    ("I'm angry about the fees", "complaint"),
    ("do you offer cashback on the gold card", "other"),
    ("can I open an account for my daughter", "faq.opening_hours"),      # a real confusion: "open"
    ("is my loan application approved", "other"),
    ("hello", "other"),
    ("I paid the bill but it still says due", "refund.status"),
    ("the bill payment failed but money left my account", "dispute.duplicate"),
    ("block the payment to PowerCo, they took it twice", "dispute.duplicate"),
    ("what's the interest on a fixed deposit", "other"),
    ("I want a refund for the double charge", "dispute.duplicate"),
    ("refund the second PowerCo payment", "dispute.duplicate"),
    ("my card was charged for a hotel I never stayed at", "dispute.not_received"),
    ("open a dispute, the item never arrived", "dispute.not_received"),
    ("balance shows less, I think I was charged twice", "dispute.duplicate"),
    ("the ATM took my card, block it", "card.block"),
    ("why is my balance lower after the refund", "refund.status"),
    ("is the branch open, I want to complain in person", "faq.opening_hours"),
]


def evaluate(temperature: float = CALIBRATED_T) -> list[dict]:
    rows = []
    for text, gold in TEST:
        c = classify(text, temperature)
        rows.append({"message": text, "gold": gold, "predicted": c["intent"], "confidence": c["confidence"],
                     "band": c["band"], "right": c["intent"] == gold})
    return rows


def ece(rows: list[dict], bins: int = 5) -> float:
    """Expected calibration error: in each confidence bin, |accuracy − mean confidence|, weighted by size."""
    total, n = 0.0, len(rows)
    for b in range(bins):
        lo, hi = 0.0 + b / bins, (b + 1) / bins
        inb = [r for r in rows if lo <= r["confidence"] < hi or (b == bins - 1 and r["confidence"] == 1.0)]
        if inb:
            acc = sum(r["right"] for r in inb) / len(inb)
            conf = sum(r["confidence"] for r in inb) / len(inb)
            total += abs(acc - conf) * len(inb) / n
    return round(total, 3)


def calibration() -> list[dict]:
    out = []
    for name, t in (("raw (over-confident)", RAW_T), ("calibrated", CALIBRATED_T)):
        rows = evaluate(t)
        acts = [r for r in rows if r["band"] == "act"]
        out.append({"scores": name, "temperature": t, "accuracy": f"{sum(r['right'] for r in rows) / len(rows):.0%}",
                    "mean confidence": round(sum(r["confidence"] for r in rows) / len(rows), 2),
                    "ECE": ece(rows), "acted on": len(acts),
                    "wrong actions": sum(not r["right"] for r in acts)})
    return out


def fit_temperature(grid=None) -> float:
    """Pick the temperature with the lowest ECE on the test set (a simple form of temperature scaling)."""
    grid = grid or [round(0.1 + 0.05 * i, 2) for i in range(10)]
    return min(grid, key=lambda t: ece(evaluate(t)))


BANDS = [   # the Advanced deck's three bands on 1 M messages a day (illustrative), with act ≥ 0.85, ask < 0.6
    {"band": "act (≥ 0.85)", "share": "82%", "messages a day": 820_000, "accuracy": "97.8%",
     "what happens": "route straight away"},
    {"band": "confirm (0.6-0.85)", "share": "11%", "messages a day": 110_000, "accuracy": "81%",
     "what happens": "\"Is this about PowerCo?\""},
    {"band": "ask (< 0.6)", "share": "7%", "messages a day": 70_000, "accuracy": "52%",
     "what happens": "one open question"},
]


def expected_cost(p_wrong_acted: float, p_asked: float, c_wrong: float = 40.0, c_ask: float = 2.0) -> float:
    """Cost per message (¢) of a threshold: wrong actions × 40¢ (a wrong dispute, an upset customer) plus
    questions × 2¢ (an extra turn and a wait)."""
    return p_wrong_acted * c_wrong + p_asked * c_ask


# ------------------------------------------------------------------ Agents 29 · skip the LLM
ROUTES = {   # path: (share of 1 M messages, cost per message in ¢, seconds)
    "code": (0.35, 0.0, 0.05),
    "single call": (0.25, 0.5, 1.2),
    "agent": (0.30, 3.0, 9.0),
    "clarify": (0.10, 0.1, 0.8),
}
QUALITY = [   # per-intent quality on each path, from offline evals (the Advanced deck)
    {"intent": "balance.check", "code": "100%", "single call": "97%", "agent": "99%", "chosen": "code"},
    {"intent": "refund.status", "code": "71%", "single call": "96%", "agent": "97%", "chosen": "single call"},
    {"intent": "faq.opening_hours", "code": "-", "single call": "98%", "agent": "98%", "chosen": "single call"},
    {"intent": "dispute.duplicate", "code": "-", "single call": "41%", "agent": "89%", "chosen": "agent"},
]


def daily_cost(routes: dict = ROUTES, per_day: int = 1_000_000) -> dict:
    usd = sum(share * cents / 100 * per_day for share, cents, _ in routes.values())
    wait = sum(share * secs for share, _, secs in routes.values())
    return {"cost a day": round(usd), "cost a month": round(usd * 30), "mean wait (s)": round(wait, 1)}


def route_table(per_day: int = 1_000_000, peak_per_second: float = 35) -> list[dict]:
    rows = []
    for path, (share, cents, secs) in ROUTES.items():
        rate = share * peak_per_second
        rows.append({"path": path, "share": f"{share:.0%}", "messages a day": round(share * per_day),
                     "cost each": f"{cents}¢", "time each (s)": secs, "a day": f"${share * cents / 100 * per_day:,.0f}",
                     "peak per second": round(rate, 1), "in flight at peak": round(rate * secs, 1)})
    return rows


def compare_routing() -> list[dict]:
    all_agent = {"agent": (1.0, 3.0, 9.0)}
    return [{"design": "everything to the agent"} | daily_cost(all_agent),
            {"design": "routed by intent"} | daily_cost()]
