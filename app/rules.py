from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app import config


@dataclass
class Case:
    id: int
    dispute_type: str
    amount: Decimal
    deadline: date
    order_amount: Decimal
    shipping_address: str
    tracking_number: str | None
    delivery_address: str | None
    shipment_status: str | None
    delivered_at: object
    removed: list
    payments: list  # captured payment amounts


def decide(case, today):
    if case.deadline < today:
        return "ACCEPT", "The deadline has passed."
    if case.amount != case.order_amount:
        return "NEEDS_PROOF", "Dispute and order amounts conflict."

    if case.dispute_type == "charged_twice":
        if "payments" in case.removed or not case.payments:
            return "NEEDS_PROOF", "Payment records are missing."
        if any(p != case.amount for p in case.payments):
            return "NEEDS_PROOF", "Payment amounts conflict."
        if len(case.payments) > 1:
            return "ACCEPT", "This order was charged more than once."
        return "FIGHT", "This order has only one charge."

    if case.dispute_type == "item_not_received":
        if "delivery" not in case.removed and case.shipment_status == "lost":
            return "ACCEPT", "The parcel was lost."
        if "tracking" in case.removed or not case.tracking_number:
            return "NEEDS_PROOF", "Tracking number is missing."
        if ("delivery" in case.removed or case.shipment_status != "delivered"
                or not case.delivered_at):
            return "NEEDS_PROOF", "Proof of delivery is missing."
        if case.delivery_address != case.shipping_address:
            return "NEEDS_PROOF", "Delivery address conflicts with the order."
        return "FIGHT", "Tracking shows delivery to the order address."

    return "NEEDS_PROOF", "Unknown dispute type."


def priority(case, recommendation, today,
             cost_per_hour=config.STAFF_COST_PER_HOUR):
    days_left = (case.deadline - today).days
    if days_left < 0:
        return Decimal("0.00")
    cost = cost_per_hour * config.HANDLING_MINUTES[recommendation] / 60
    value = case.amount * config.EVIDENCE_WEIGHT[recommendation] - cost
    return (value / (days_left + 1)).quantize(Decimal("0.01"))