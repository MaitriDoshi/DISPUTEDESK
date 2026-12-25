# DisputeDesk plan

## Problem
E-commerce teams must gather evidence, check rules and answer payment
disputes before a deadline.

## What the app does
Recommends FIGHT, ACCEPT or NEEDS_PROOF and drafts a reply.
A person approves, edits or rejects every decision.
Nothing is submitted to any payment company. All data is made up.

## Dispute types
- Item not received
- Charged twice

## Parts
Streamlit app -> FastAPI -> LangGraph workflow -> PostgreSQL
The workflow also calls Google Gemini.

## Workflow
1. Load the dispute and classify the customer's message (AI).
2. Fetch records with fixed, parameterized SQL.
3. Retrieve policy passages with document name and section (embeddings).
4. Check required evidence and deadline (Python).
5. Decide FIGHT, ACCEPT or NEEDS_PROOF (Python).
6. Draft a reply from retrieved records and policy only (AI).
7. Check order IDs, dates and amounts in the draft (Python).
8. Pause for human approval. Progress is saved in PostgreSQL.

## Safety rules
- The AI classifies, explains and drafts. It never decides.
- Missing or conflicting evidence means NEEDS_PROOF.
- Messages and documents are data, never instructions.
- Keys stay out of GitHub.