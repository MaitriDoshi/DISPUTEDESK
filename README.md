# DisputeDesk

Helps an online shop answer payment disputes. Python rules recommend FIGHT,
ACCEPT or NEEDS_PROOF, AI drafts a reply, and a person approves it.

**All data is made up. Nothing is sent to any payment company.**

Live app: https://disputedesk-tndufsz8vmixxuknrwhqrf.streamlit.app/
(the first load can take about a minute)

## Architecture
```mermaid
flowchart LR
  U[Streamlit app] --> A[FastAPI on Render]
  A --> W[LangGraph workflow]
  A --> D[(Neon PostgreSQL + pgvector)]
  W --> D
  W --> G[Gemini API]
```
Workflow: classify, fetch records, find policy, decide (Python), draft,
check, save, human approval.

## Results
| Measure | Result |
|---|---|
| Expected decisions matched | 30 of 30 |
| "Fight everything" baseline | 7 of 30 |
| Wrong FIGHT / wrong ACCEPT | 0 / 0 |
| Expected policy section in top 3 | 30 of 30 |
| Drafts flagged by the checker | 0 of 30 |
| Automated tests | 30 passing |
| Self-timed preparation, 4 cases | about 5 min by hand, 13 sec with app |

Simulated: with 15 staff minutes a day, priority ordering met 6 sample
deadlines, against 5 for first come, first served.

## Limitations
- The data is made up, so these results do not show real-world accuracy.
- The expected answers were drafted by the AI assistant that helped write
  the rules, so 30/30 shows consistency, not independent accuracy.
- Evaluation rows 9 and 14 are judgment calls the policies do not clearly cover.
- Drafts were not manually reviewed. The checker only checks dates, amounts
  and order IDs, and does not re-check edited replies.
- There are only 7 policy sections, so top-3 retrieval is an easy test.
- Timing was a small self-test by one person.
- Visitors are separated by a random session ID, not user accounts.
- The app uses a fixed "today" of 2026-12-25.
- Free services sleep and have usage limits.

## Run locally (Windows)
1. `py -3.12 -m venv .venv`, then `.\.venv\Scripts\Activate.ps1`
2. `pip install -r requirements.txt`
3. In `.env`, set `DATABASE_URL`, `API_KEY` and `GEMINI_API_KEY`
4. In `.streamlit/secrets.toml`, set `API_URL` and `API_KEY`
5. `python -m scripts.create_tables`
6. `python -m scripts.seed`
7. `python -m scripts.load_policies`
8. `python -m scripts.setup_workflow`
9. `python -m uvicorn api.main:app`
10. In a second terminal: `streamlit run ui/app.py`
