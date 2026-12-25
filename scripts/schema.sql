CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date DATE NOT NULL,
    item TEXT NOT NULL,
    amount NUMERIC(10,2) NOT NULL,
    shipping_address TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    amount NUMERIC(10,2) NOT NULL,
    paid_at TIMESTAMP NOT NULL,
    transaction_ref TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS shipments (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    tracking_number TEXT,
    delivery_address TEXT NOT NULL,
    status TEXT NOT NULL,
    delivered_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS disputes (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    dispute_type TEXT NOT NULL
        CHECK (dispute_type IN ('item_not_received', 'charged_twice')),
    amount NUMERIC(10,2) NOT NULL,
    customer_message TEXT NOT NULL,
    opened_on DATE NOT NULL,
    deadline DATE NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    visitor_id TEXT,
    removed_evidence TEXT[] NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS policy_chunks (
    id SERIAL PRIMARY KEY,
    document_name TEXT NOT NULL,
    section TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(768)
);

CREATE TABLE IF NOT EXISTS decisions (
    id SERIAL PRIMARY KEY,
    dispute_id INTEGER NOT NULL REFERENCES disputes(id),
    visitor_id TEXT,
    recommendation TEXT NOT NULL
        CHECK (recommendation IN ('FIGHT', 'ACCEPT', 'NEEDS_PROOF')),
    reason TEXT NOT NULL,
    draft TEXT,
    human_action TEXT
        CHECK (human_action IN ('approve', 'edit', 'reject')),
    final_reply TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    dispute_id INTEGER NOT NULL REFERENCES disputes(id),
    visitor_id TEXT,
    event TEXT NOT NULL,
    details TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);


CREATE TABLE IF NOT EXISTS ai_usage (
    case_id INTEGER NOT NULL,
    visitor_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);