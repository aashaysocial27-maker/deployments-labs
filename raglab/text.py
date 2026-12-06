"""Words, stems and meaning groups shared by the offline search pieces (BM25, the toy embeddings, the offline
reranker and query rewriter). None of this is a language model: it's small, fixed and readable on purpose."""
from __future__ import annotations

import re

STOP = set("a an the is are was were i my me you your we our us to of for in on at it this that be do does did can "
           "could would should will how what when why who which with and or but if please hi hello about from has have "
           "had there their they them as by so not no any its it's i'm i've get got just also than then there's into "
           "up out ka ki ke hai ho gaya kya".split())

CODE = re.compile(r"\b(?:[A-Z]{2,5}-\d+|\d[\d ,.]*\d|\d)\b")


def stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens(text: str, keep_stop: bool = False) -> list[str]:
    """Lowercase word tokens; codes like POL-07 and DR-4471 stay whole."""
    raw = re.findall(r"[a-z]{2,5}-\d+|₹?\d[\d,]*(?:\.\d+)?%?|[a-z]+", text.lower())
    return [stem(t) if t.isalpha() else t for t in raw if keep_stop or t not in STOP]


# Meaning groups: words a person would treat as the same idea here. The toy embedding gives each group one
# dimension, so "charged twice" and "taken twice" and "do baar kat gaya" land close together.
GROUPS = {
    "duplicate": "duplicate twice double two times again repeat baar",
    "refund": "refund reversal reverse revers back return wapas credit reimburse",
    "time": "long when day days time fast quick soon kab week take takes arrive",
    "bill": "bill bills biller electricity bijli powerco utility",
    "card": "card cards",
    "payment": "payment pay paid charge charged paisa money kat debit debited taken took went left",
    "notify": "told tell notify notified notification sms text message alert alerts email inform know",
    "report": "report reporting problem",
    "fee": "fee fees cost costs price much free penalty charge",
    "dispute": "dispute chargeback disagree wrong merchant",
    "cancel": "cancel cancelled cancelling stop undo",
    "lost": "lost stolen missing thief freeze find",
    "abroad": "abroad international travel overseas foreign swift",
    "interest": "interest rate rates saver savings fixed",
    "loan": "loan loans repay repayment early off",
    "overdraft": "overdraft borrow borrowing limit",
    "complaint": "complaint complain ombudsman unhappy happy",
    "close": "close closing closed",
    "fraud": "fraud scam scammed otp pin password",
    "branch": "branch branches open opening hours saturday sunday",
    "letter": "letter paper post copy",
    "statement": "statement statements",
    "directdebit": "direct standing order",
    "transfer": "transfer transfers send swift",
    "account": "account accounts",
}
GROUP_OF: dict[str, str] = {}
for g, ws in GROUPS.items():
    for w in ws.split():
        GROUP_OF.setdefault(stem(w), g)


def groups(text: str) -> list[str]:
    return [GROUP_OF[t] for t in tokens(text) if t in GROUP_OF]


def norm(t: str) -> str:
    return " ".join(t.lower().split())
