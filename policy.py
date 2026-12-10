"""A fictional CAD purchasing policy. All thresholds and examples are synthetic."""
from decimal import Decimal, InvalidOperation

POLICY = {
    "P1": "Every request must include a business purpose and a positive amount in CAD.",
    "P2": "Requests of CAD 5,000 or more must include at least two supplier quotes.",
    "P3": "Requests of CAD 25,000 or more must include a finance review reference.",
    "P4": "Every request must identify whether personal data is involved. If it is, include a privacy review reference.",
    "P5": "A human reviewer makes the purchasing decision. A complete checklist does not authorize spending.",
}
FIELDS = {"purpose", "amount", "quotes", "finance", "personal_data", "privacy"}
EXAMPLES = {
    "New software subscription": dict(purpose="Purchase a scheduling tool for the service desk.", amount="7800", quotes=1, finance="", personal_data="yes", privacy=""),
    "Equipment replacement": dict(purpose="Replace two failing warehouse scanners.", amount="3800", quotes=1, finance="", personal_data="no", privacy=""),
}


def review(request):
    if not isinstance(request, dict) or set(request) - FIELDS:
        raise ValueError("Send an object containing only purchase request fields.")
    values = {}
    for key in ("purpose", "finance", "privacy", "personal_data"):
        value = request.get(key, "")
        if not isinstance(value, str) or len(value) > 1200:
            raise ValueError(f"Invalid text for {key}.")
        values[key] = value.strip()
    data = values["personal_data"] or "unknown"
    if data not in ("yes", "no", "unknown"):
        raise ValueError("Personal data must be yes, no or unknown.")
    amount = request.get("amount")
    if amount in (None, ""):
        amount = None
    else:
        try:
            amount = Decimal(str(amount))
        except InvalidOperation:
            raise ValueError("Enter a valid amount in CAD.") from None
        if not amount.is_finite() or not 0 < amount <= 1_000_000_000 or amount != amount.quantize(Decimal(".01")):
            raise ValueError("Enter a positive CAD amount with at most two decimal places, up to one billion.")
    quotes = request.get("quotes")
    if quotes is not None and (type(quotes) is not int or not 0 <= quotes <= 1000):
        raise ValueError("Quote count must be a whole number from 0 to 1,000.")
    findings = []

    def add(clause, status, message):
        findings.append(dict(clause=clause, status=status, message=message, citation=POLICY[clause]))

    missing = [label for label, value in (("business purpose", values["purpose"]), ("amount in CAD", amount)) if not value]
    add("P1", "needs information" if missing else "documented",
        "Provide the " + " and ".join(missing) + "." if missing else "Business purpose and amount supplied.")
    for clause, threshold, evidence, missing_message in [
        ("P2", 5000, quotes is not None and quotes >= 2, "Provide at least two supplier quotes."),
        ("P3", 25000, bool(values["finance"]), "Provide the finance review reference."),
    ]:
        if amount is None:
            add(clause, "unresolved", "The amount is needed to determine whether this clause applies.")
        elif amount < threshold:
            add(clause, "not applicable", "The amount is below this clause’s threshold.")
        else:
            add(clause, "documented" if evidence else "needs information",
                "Required evidence reported by requester." if evidence else missing_message)
    if data == "unknown":
        add("P4", "unresolved", "Clarify whether the purchase involves personal data.")
    elif data == "yes" and not values["privacy"]:
        add("P4", "needs information", "Provide the privacy review reference.")
    else:
        add("P4", "documented", "Privacy review reference supplied." if data == "yes" else "Requester reports no personal data.")
    gaps = [row for row in findings if row["status"] in ("needs information", "unresolved")]
    return dict(status="Information needed" if gaps else "Ready for human review",
                findings=findings, open_items=len(gaps), decision_policy=POLICY["P5"])
