from dotenv import load_dotenv

from app.db import connect
from app.policy import embed, search, split_policies

load_dotenv()
rows = [
    (doc, section, body, embed(f"title: {doc} | text: {section}. {body}"))
    for doc, section, body in split_policies()
]

with connect() as conn:
    conn.execute("DELETE FROM policy_chunks")
    for row in rows:
        conn.execute(
            "INSERT INTO policy_chunks (document_name, section, content, "
            "embedding) VALUES (%s, %s, %s, %s::vector)", row)
print("Loaded", len(rows), "policy sections")

for question in ["the parcel has no tracking number",
                 "one order was charged two times"]:
    print("\n" + question)
    for doc, section, _ in search(question):
        print("  ", doc, "/", section)