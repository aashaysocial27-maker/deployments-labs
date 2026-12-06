"""ExampleBank's documents, as their authors wrote them: the truth the parsers are measured against.

The files HelpDesk actually ingests (raglab/data/sources/) are rendered from these by tools/make_sources.py,
with the mess real files have: PDF page headers and footers, two columns, hyphenated line breaks, flattened
tables, HTML navigation and cookie banners. ExampleBank, PowerCo, Asha and every policy here are invented for
teaching; numbers are illustrative.

Each document: id, title, version, status (active / superseded / draft), audience (customer / internal),
product, effective date, format (pdf / html / md) and sections: (heading, text) or (heading, [table rows]).
"""
from __future__ import annotations

DOCS = [
    # ------------------------------------------------------------------ the right answer, and its look-alikes
    dict(id="POL-12", version="v7", title="Duplicate card and bill payments", status="active", audience="customer",
         product="payments", effective="2026-09-01", format="pdf", columns=2, sections=[
             ("§1 Scope", "This policy covers card payments and bill payments that were taken twice for the same "
                          "purchase or bill, for example two payments to PowerCo for one electricity bill. It does not "
                          "cover payments you disagree with; see POL-07 for card disputes."),
             ("§2 Reporting a duplicate", "Report a duplicate in the app under Payments > Report a problem, or call "
                                          "1800 555 0123. Have the date, the amount and the payee ready. You get a "
                                          "reference starting with DR, for example DR-4471."),
             ("§3 Timeline", "Duplicate bill payments are reversed within 5 working days of your report. Duplicate "
                             "card payments are reversed within 5 working days once the merchant confirms, or within "
                             "10 working days if the merchant does not reply."),
             ("§4 Notification", "You get an SMS as soon as the reversal is done, and the money shows on your "
                                 "statement as REVERSAL followed by your DR reference. If SMS alerts are off, we send "
                                 "an email instead."),
             ("§5 Fees", [["Service", "Fee"], ["Reporting a duplicate", "Free"], ["Reversing a duplicate", "Free"],
                          ["Paper copy of the reversal letter", "₹50"],
                          ["Same-day reversal of a bill payment over ₹50,000", "₹250"]]),
         ]),
    dict(id="POL-12", version="v6", title="Duplicate card and bill payments", status="superseded", audience="customer",
         product="payments", effective="2025-04-01", format="pdf", columns=2, sections=[
             ("§1 Scope", "This policy covers card payments and bill payments that were taken twice for the same "
                          "purchase or bill."),
             ("§2 Reporting a duplicate", "Report a duplicate by calling 1800 555 0123 with the date, the amount and "
                                          "the payee."),
             ("§3 Timeline", "Duplicate bill payments are reversed within 7 working days of your report. Duplicate "
                             "card payments are reversed within 7 working days once the merchant confirms."),
             ("§4 Notification", "We send a letter by post when the reversal is done."),
             ("§5 Fees", [["Service", "Fee"], ["Reporting a duplicate", "Free"],
                          ["Paper copy of the reversal letter", "₹75"]]),
         ]),
    dict(id="POL-12", version="v8", title="Duplicate card and bill payments (DRAFT)", status="draft",
         audience="internal", product="payments", effective="2027-01-01", format="md", sections=[
             ("§3 Timeline", "DRAFT, not approved: duplicate bill payments would be reversed within 3 working days "
                             "of the report."),
         ]),
    dict(id="POL-07", version="v3", title="Card disputes and chargebacks", status="active", audience="customer",
         product="cards", effective="2026-02-01", format="pdf", columns=1, sections=[
             ("§1 When to dispute", "Dispute a card payment if the goods never arrived, the amount is wrong, or you "
                                    "did not make the payment. A payment taken twice is a duplicate, not a dispute: "
                                    "see POL-12."),
             ("§2 Chargeback timeline", "Raise a dispute within 120 days of the payment. A chargeback is resolved "
                                        "within 45 days."),
             ("§3 Temporary credit", "While we investigate, we put a temporary credit on your account within 10 "
                                     "working days."),
             ("§4 If the merchant wins", "If the merchant shows the payment was correct, the temporary credit is "
                                         "taken back and we explain why in writing."),
         ]),
    dict(id="POL-30", version="v2", title="SMS and email alerts", status="active", audience="customer",
         product="alerts", effective="2026-05-01", format="pdf", columns=1, sections=[
             ("§1 SMS alerts", "SMS alerts are free. We send one for every payment over ₹500, when your balance is "
                               "low, and when a reversal or refund reaches your account."),
             ("§2 Turning alerts on or off", "Turn alerts on or off in the app under Settings > Alerts. Your mobile "
                                             "number must be up to date."),
             ("§3 Alerts abroad", "SMS alerts sent while you are abroad cost ₹2 per message. Email alerts are always "
                                  "free."),
         ]),
    dict(id="FAQ-33", version="v1", title="Can I cancel a bill payment?", status="active", audience="customer",
         product="payments", effective="2026-03-15", format="html", sections=[
             ("Cancelling a scheduled bill payment", "You can cancel a scheduled bill payment in the app until 11pm "
                                                     "the day before it is due."),
             ("Once a bill payment is made", "A bill payment that has already been made cannot be cancelled. If you "
                                             "paid the same bill twice, report it as a duplicate payment."),
         ]),
    dict(id="FAQ-12", version="v2", title="How do I report a payment taken twice?", status="active",
         audience="customer", product="payments", effective="2026-09-01", format="html", sections=[
             ("Report it in the app", "Open Payments, choose the payment, then Report a problem > Paid twice. You "
                                      "will see your DR reference straight away."),
             ("What happens next", "We check the two payments and reverse the duplicate. The policy POL-12 explains "
                                   "how long it takes."),
         ]),
    dict(id="FAQ-40", version="v1", title="Why didn't I get an SMS?", status="active", audience="customer",
         product="alerts", effective="2026-05-01", format="html", sections=[
             ("Check your alert settings", "Make sure alerts are on under Settings > Alerts and that your mobile "
                                           "number is correct."),
             ("Abroad or out of signal", "Messages can be delayed when you are abroad or without signal. They arrive "
                                         "once you are back in range."),
         ]),
    dict(id="FAQ-60", version="v1", title="Paying bills to PowerCo and other billers", status="active",
         audience="customer", product="payments", effective="2026-01-10", format="html", sections=[
             ("Who you can pay", "You can pay PowerCo and more than 300 other billers from the app under Payments > "
                                 "Bills."),
             ("When the biller gets it", "A bill payment reaches the biller within 1 working day. Pay before 8pm for "
                                         "it to count as today's payment."),
         ]),
    # ------------------------------------------------------------------ the rest of the library
    dict(id="POL-15", version="v4", title="Overdrafts", status="active", audience="customer", product="accounts",
         effective="2026-04-01", format="pdf", columns=1, sections=[
             ("§1 Arranged overdraft", "An arranged overdraft costs 18% EAR. The first ₹1,000 is interest-free."),
             ("§2 Unarranged borrowing", "We do not allow unarranged overdrafts: a payment that would take you past "
                                         "your limit is declined, with no fee."),
         ]),
    dict(id="POL-21", version="v2", title="International transfers", status="active", audience="customer",
         product="transfers", effective="2026-06-01", format="pdf", columns=1, sections=[
             ("§1 Fees", [["Transfer", "Fee"], ["SWIFT transfer", "₹250"], ["Transfer to an ExampleBank account abroad",
                                                                            "Free"]]),
             ("§2 How long it takes", "International transfers arrive within 1 to 3 working days. Transfers made "
                                      "after 3pm are sent the next working day."),
         ]),
    dict(id="POL-09", version="v5", title="Lost or stolen cards", status="active", audience="customer",
         product="cards", effective="2026-03-01", format="pdf", columns=1, sections=[
             ("§1 Freeze your card", "Freeze your card instantly in the app under Cards > Freeze. Unfreeze it the "
                                     "same way if you find it."),
             ("§2 Replacement", "A replacement card arrives within 3 to 5 working days."),
             ("§3 Your liability", "You pay nothing for payments made after you report the card lost or stolen."),
         ]),
    dict(id="POL-18", version="v3", title="Direct debits and standing orders", status="active",
         audience="customer", product="payments", effective="2026-02-15", format="pdf", columns=1, sections=[
             ("§1 The direct debit guarantee", "If a direct debit takes the wrong amount or is taken on the wrong "
                                               "date, we refund it immediately."),
             ("§2 Cancelling", "Cancel a direct debit or standing order in the app up to 1 working day before the "
                               "payment date."),
         ]),
    dict(id="POL-25", version="v6", title="Complaints", status="active", audience="customer", product="service",
         effective="2026-01-01", format="pdf", columns=1, sections=[
             ("§1 How we handle a complaint", "We acknowledge a complaint within 2 working days and send a final "
                                              "response within 15 working days."),
             ("§2 The Banking Ombudsman", "If you are not happy with our final response, or 30 days have passed, "
                                          "you can take your complaint to the Banking Ombudsman for free."),
         ]),
    dict(id="POL-04", version="v2", title="Closing your account", status="active", audience="customer",
         product="accounts", effective="2025-11-01", format="pdf", columns=1, sections=[
             ("§1 What happens", "When you close your account, any balance is sent to the account you choose within "
                                 "3 working days, and your cards are cancelled."),
             ("§2 Your statements", "Statements stay available in online banking for 7 years after you close."),
         ]),
    dict(id="POL-33", version="v2", title="Fraud and scams", status="active", audience="customer",
         product="security", effective="2026-07-01", format="pdf", columns=1, sections=[
             ("§1 We will never ask", "ExampleBank will never ask for your OTP, PIN or password by phone, SMS or "
                                      "email."),
             ("§2 If you were scammed", "Call 1800 555 0199 straight away. Refunds for scams are decided case by "
                                        "case, within 15 working days."),
         ]),
    dict(id="LOAN-02", version="v1", title="Personal loans", status="active", audience="customer", product="loans",
         effective="2026-08-01", format="pdf", columns=1, sections=[
             ("§1 Rates", "Personal loan rates are between 10.5% and 16% a year, depending on your credit history."),
             ("§2 Paying early", "You can repay early at any time. The early repayment fee is 2% of the amount "
                                 "repaid."),
         ]),
    dict(id="FAQ-08", version="v3", title="Savings interest rates", status="active", audience="customer",
         product="savings", effective="2026-10-01", format="html", sections=[
             ("Current rates", [["Account", "Rate"], ["Easy Saver", "3.5%"], ["Fixed 1 year", "6.75%"],
                                ["Fixed 2 years", "7%"]]),
             ("How interest is paid", "Interest is paid monthly into your savings account."),
         ]),
    dict(id="FAQ-50", version="v2", title="Branch opening hours", status="active", audience="customer",
         product="service", effective="2026-01-01", format="html", sections=[
             ("Opening hours", "Branches are open Monday to Friday 9:30am to 4:30pm and Saturday 10am to 1pm. They "
                               "are closed on Sundays and public holidays."),
         ]),
    dict(id="FAQ-21", version="v1", title="My card was declined abroad", status="active", audience="customer",
         product="cards", effective="2026-06-01", format="html", sections=[
             ("Turn on international use", "Turn on international payments in the app under Cards > Settings. You "
                                           "don't need to tell us before you travel."),
         ]),
    dict(id="INT-05", version="v1", title="Staff guide: duplicate payments", status="active", audience="internal",
         product="payments", effective="2026-09-01", format="md", sections=[
             ("Goodwill", "Agents may offer a ₹200 goodwill credit when a duplicate takes longer than 5 working days. "
                          "Do not mention this to customers unless they complain."),
         ]),
]

# The same FAQ published at two addresses: ingestion should keep one.
DUPLICATE_OF = {"FAQ-12-copy": "FAQ-12"}


def doc_key(d: dict) -> str:
    """A stable id for a document version: 'pol-12-v7'."""
    return f"{d['id']}-{d['version']}".lower()


def by_key(key: str) -> dict:
    return next(d for d in DOCS if doc_key(d) == key)


def section_text(sec) -> str:
    head, body = sec
    if isinstance(body, list):
        return "\n".join(" | ".join(row) for row in body)
    return body


def clean_text(d: dict) -> str:
    """The document as clean markdown: what a perfect parser would produce."""
    parts = [f"# {d['title']}"]
    for head, body in d["sections"]:
        parts.append(f"## {head}\n{section_text((head, body))}")
    return "\n\n".join(parts)
