import re
from decimal import Decimal


def check_draft(draft, order_id, dates, amounts):
    problems = []
    for found in re.findall(r"\b\d{4}-\d{2}-\d{2}\b", draft):
        if found not in dates:
            problems.append(f"Unknown date: {found}")
    money = r"[$€£₹]\s?(\d[\d,]*(?:\.\d+)?)|(?<![\d.])(\d[\d,]*\.\d{2})(?!\d)"
    allowed = {Decimal(a) for a in amounts}
    for groups in re.findall(money, draft):
        found = (groups[0] or groups[1]).replace(",", "")
        if Decimal(found) not in allowed:
            problems.append(f"Unknown amount: {found}")
    for found in re.findall(r"\border(?:\s+ID)?\s*[#:]?\s*(\d+)", draft, re.I):
        if int(found) != order_id:
            problems.append(f"Unknown order: {found}")
    other = (r"\b\d{1,2}/\d{1,2}/\d{2,4}\b|\bMay \d|\b(January|February|March|"
             r"April|June|July|August|September|October|November|December)\b")
    if re.search(other, draft):
        problems.append("A date is in a format that cannot be checked")
    return problems