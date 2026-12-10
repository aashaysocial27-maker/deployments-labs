"""Step 4 · Rewrite the query: concepts 11 (query rewriting) and 12 (HyDE).

    from raglab import rewrite
    rewrite.rewrite("and will I be told?", history=[asha_question, answer])        # offline rules
    rewrite.rewrite(q, history, model="haiku")                                    # a model rewrites it
    rewrite.hyde("How long will the refund take?")                                # a pretend answer to search with

Search only sees the words you give it. "and will I be told?" has none of the right ones: the subject (a duplicate
bill payment) is in the conversation, not the message. Rewriting puts it back. HyDE goes further: it searches with
a made-up answer, because an answer looks more like the document than a question does.
"""
from __future__ import annotations

import random
import re

from llmlab import sim

from . import text as T

FOLLOW_UP = re.compile(r"^(and|also|what about|how about|ok|okay|so|then|but)\b|\b(it|that|this|they|them|one)\b",
                       re.I)
# The subjects HelpDesk's conversations are usually about: meaning groups -> a plain phrase.
TOPICS = [
    ({"duplicate", "bill"}, "a duplicate bill payment"),
    ({"duplicate", "card"}, "a duplicate card payment"),
    ({"duplicate"}, "a duplicate payment"),
    ({"lost", "card"}, "a lost or stolen card"),
    ({"lost"}, "a lost or stolen card"),
    ({"transfer"}, "an international (SWIFT) transfer"),
    ({"abroad"}, "an international (SWIFT) transfer"),
    ({"dispute"}, "a card dispute (chargeback)"),
    ({"loan"}, "a personal loan"),
    ({"overdraft"}, "an overdraft"),
    ({"complaint"}, "a complaint"),
    ({"fraud"}, "a scam or fraud"),
    ({"directdebit"}, "a direct debit"),
    ({"interest"}, "savings interest"),
]
PRONOUNS = re.compile(r"\b(the new one|the new card|it|that|this|they|them)\b", re.I)


def is_follow_up(question: str, history: list[str] | None) -> bool:
    return bool(history) and (len(question.split()) <= 8 or bool(FOLLOW_UP.search(question)))


def topic(history: list[str]) -> str:
    """The subject of the conversation so far: from the customer's last message (history alternates
    customer, assistant, customer, ...)."""
    customer = history[-2] if len(history) >= 2 else history[-1]
    g = set(T.groups(customer))
    for need, phrase in TOPICS:
        if need <= g:
            return phrase
    words = [w for w in re.findall(r"[A-Za-z]+", customer) if w.lower() not in T.STOP and len(w) > 3]
    return " ".join(words[:5])


def rewrite_offline(question: str, history: list[str] | None = None) -> str:
    """Rule-based: if it's a follow-up, put the conversation's subject into the question."""
    if not is_follow_up(question, history):
        return question
    q = re.sub(r"^(and|also|so|then|but|ok|okay)\s+", "", question.strip(), flags=re.I).rstrip("?. ")
    subject = topic(history)
    if PRONOUNS.search(q):
        q = PRONOUNS.sub(lambda m: "the replacement card" if "new" in m.group(1).lower() and "card" in subject
                         else subject, q, count=1)
    else:
        q = f"{q} about {subject}"
    return q[0].upper() + q[1:] + "?"


REWRITE_SYSTEM = ("You rewrite a bank customer's latest message into one standalone search query for the bank's "
                  "help documents. Use the conversation to fill in what the message refers to. Keep the customer's "
                  "meaning; don't answer it. Reply with the query only, on one line.")


def rewrite(question: str, history: list[str] | None = None, model: str | None = None,
            session: dict | None = None) -> tuple[str, str]:
    """(rewritten query, who rewrote it). Offline rules unless a model is given and answers."""
    if not model:
        return rewrite_offline(question, history), "offline rules"
    from llmlab import providers
    convo = "\n".join(f"{'Customer' if i % 2 == 0 else 'Assistant'}: {t}" for i, t in enumerate(history or []))
    r = providers.run(model, providers.Request(system=REWRITE_SYSTEM, user=f"Conversation:\n{convo}\n\n"
                                               f"Latest message: {question}", max_tokens=100), session)
    if r.provider == "offline":
        return rewrite_offline(question, history), "offline rules (no model answered)"
    return r.text.strip().split("\n")[0].strip('" '), f"{r.provider} · {r.model}"


# ----------------------------------------------------------------------------- HyDE (concept 12)
HYDE_SYSTEM = ("Write a short paragraph (2 sentences) that could appear in a bank's policy document and answers "
               "the question. Use the language a policy uses. It's fine to guess the details: it will only be used "
               "to search, never shown to a customer.")


def hyde_offline(question: str) -> str:
    """A pretend answer from the LLM track's 'memory': plausible, policy-sounding, possibly wrong (LLM 21).
    That's fine: it's only used to search."""
    low = question.lower()
    if any(k in low for keys, _ in sim.UNGROUNDED for k in keys):
        return sim._ungrounded(question, random.Random(question))
    about = ", ".join(dict.fromkeys(T.groups(question))) or "this"
    return (f"Our policy on {about}: customers can do this in the app or by phone, and it is usually done within a "
            f"few working days.")


def hyde(question: str, model: str | None = None, session: dict | None = None) -> tuple[str, str]:
    if not model:
        return hyde_offline(question), "offline (the LLM track's ungrounded 'memory')"
    from llmlab import providers
    r = providers.run(model, providers.Request(system=HYDE_SYSTEM, user=question, max_tokens=150), session)
    if r.provider == "offline":
        return hyde_offline(question), "offline (no model answered)"
    return r.text.strip(), f"{r.provider} · {r.model}"
