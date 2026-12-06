"""Lab 0 · From System Design to agents: what changes when HelpDesk stops answering and starts doing.

    from agentlab import bridge
    bridge.chatbot_vs_agent()            # one call that answers vs a loop that acts
    bridge.in_flight()                   # Little's law: 10.4 tasks/s × 9 s ≈ 94 runs in flight
    bridge.journey()                     # Asha's task, step by step, with the lab that teaches each part
"""
from __future__ import annotations

from . import agent, understand, world


def chatbot_vs_agent() -> list[dict]:
    """Asha's message through last track's HelpDesk (one grounded answer) and through this track's agent."""
    r = agent.run()
    g = agent.goal_check(r)
    return [
        {"": "RAG + System Design HelpDesk", "model calls": 1, "tools": 0, "seconds": 2.6, "cost": "≈ 0.9¢",
         "what Asha gets": "how to raise a dispute, with a citation", "money moved": "no: she still has to act",
         "can go wrong": "a wrong answer"},
        {"": "agent (this track)", "model calls": len(r.turns), "tools": r.tool_calls, "seconds": r.seconds,
         "cost": f"{r.usd * 100:.1f}¢", "what Asha gets": f"dispute {world.DISPUTE_ID} opened, SMS sent, reply",
         "money moved": "yes: a refund is on its way" if g["task done"] else "no",
         "can go wrong": "a wrong action: the wrong payment disputed, two texts, a promise the policy doesn't make"},
    ]


def in_flight(per_second: float = 10.4, seconds: float = 9.0) -> float:
    """Little's law: runs in flight = arrival rate × time each run takes."""
    return per_second * seconds


def peak_agent_rate(messages_per_day: int = 1_000_000, agent_share: float = 0.30, peak_factor: float = 3.0) -> dict:
    per_day = messages_per_day * agent_share
    avg = per_day / 86_400
    return {"agent tasks a day": round(per_day), "average per second": round(avg, 1),
            "peak per second": round(avg * peak_factor, 1),
            "runs in flight at peak (× 9 s)": round(in_flight(avg * peak_factor, 9.0))}


def journey() -> list[dict]:
    """Asha's task in the order it happens, and the lab that teaches each part."""
    c = understand.classify(world.ASHA)
    return [
        {"lab": 1, "step": "Understand", "what happens": f"intent {c['intent']} at {c['confidence']:.2f}: "
                                                         f"{c['band']}, route to the agent"},
        {"lab": 6, "step": "Recall", "what happens": "3 memories: prefers SMS, pays PowerCo by autopay, bill ≈ ₹1,200"},
        {"lab": 5, "step": "Context", "what happens": "an 8,000-token window: instructions, tools, skill, memories, "
                                                      "task"},
        {"lab": 4, "step": "Loop & plan", "what happens": "6 turns: think → act → observe, 3 lookups in parallel"},
        {"lab": 2, "step": "Use tools", "what happens": "find_debits, create_dispute (T-5531 rejected, T-5532 "
                                                        "opened), send_sms (retried with the same key)"},
        {"lab": 3, "step": "Connect", "what happens": "web search (one page tries an injection), tools through 3 "
                                                      "MCP servers"},
        {"lab": 8, "step": "Team up", "what happens": "PowerCo's own agent confirms the duplicate over A2A"},
        {"lab": 4, "step": "Loop & plan", "what happens": "reflection fixes 'refunds take 3 days' → 'within 5 "
                                                          "working days [POL-12 §3]'"},
        {"lab": 7, "step": "Remember", "what happens": "after the reply: save 'new phone number', reject the card "
                                                       "number she pasted"},
        {"lab": 9, "step": "Production", "what happens": "every step checkpointed; disputes above ₹5,000 wait for a "
                                                         "person"},
    ]


WHAT_CHANGES = [
    {"in System Design you sized": "one model call per turn", "now you size": "a loop of 6 calls and 7 tool calls",
     "new risk": "a step goes wrong and the loop keeps going", "lab": 4},
    {"in System Design you sized": "turns in flight (≈ 2 s each)", "now you size": "runs in flight (≈ 9 s each)",
     "new risk": "a crash mid-task: half done is worse than not started", "lab": 9},
    {"in System Design you sized": "tokens per turn", "now you size": "tokens per task (each turn re-sends "
                                                                      "everything)",
     "new risk": "cost grows with the square of the turns", "lab": 5},
    {"in System Design you sized": "retries for a failed call", "now you size": "retries for an action with a side "
                                                                                "effect",
     "new risk": "a retry that sends a second SMS or opens a second dispute", "lab": 2},
]
