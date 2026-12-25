# Database design (all data is made up)

## customers
- id (PK), name, email

## orders
- id (PK), customer_id (FK customers), order_date
- item, amount, shipping_address

## payments
- id (PK), order_id (FK orders), amount, paid_at
- transaction_ref, status

## shipments
- id (PK), order_id (FK orders), tracking_number (can be empty)
- delivery_address, status, delivered_at (can be empty)

## disputes
- id (PK), order_id (FK orders), dispute_type, amount
- customer_message, opened_on, deadline, status
- visitor_id (empty for shared samples)
- removed_evidence (what a visitor has hidden)

## policy_chunks
- id (PK), document_name, section, content
- embedding (vector of 768 numbers)

## decisions
- id (PK), dispute_id (FK disputes), visitor_id
- recommendation, reason, draft
- human_action, final_reply, created_at, reviewed_at

## audit_log
- id (PK), dispute_id (FK disputes), visitor_id
- event, details, created_at

## How they connect
- One customer has many orders.
- One order has many payments, shipments and disputes.
- One dispute has many decisions and audit entries.

## Notes
- Money is stored as NUMERIC(10,2), never as a decimal float.
- Priority is calculated when needed, because settings can change.
- LangGraph will add its own tables to save workflow progress.