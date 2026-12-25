from datetime import date

from decimal import Decimal

STAFF_COST_PER_HOUR = Decimal("20")
HANDLING_MINUTES = {"FIGHT": 20, "NEEDS_PROOF": 40, "ACCEPT": 5}
EVIDENCE_WEIGHT = {"FIGHT": Decimal("1.0"), "NEEDS_PROOF": Decimal("0.5"),
                   "ACCEPT": Decimal("0.0")}

TODAY = date(2026, 12, 25)
GEMINI_MODEL = "gemini-3.5-flash-lite"

MAX_RUNS_PER_VISITOR = 5  # AI runs per 24 hours
MAX_RUNS_PER_DAY = 50     # for everyone together