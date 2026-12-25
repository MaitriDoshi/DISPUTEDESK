from pathlib import Path

from google import genai
from google.genai import types

from app.db import connect


def split_policies():
    text = Path("docs/policies.md").read_text(encoding="utf-8")
    chunks, document, section = [], None, None
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:]
            chunks.append([document, section, ""])
        elif line.startswith("# "):
            document = line[2:]
        elif line.strip():
            chunks[-1][2] += line.strip() + " "
    return chunks


def embed(text):
    client = genai.Client()  # reads GEMINI_API_KEY
    result = client.models.embed_content(
        model="gemini-embedding-2",
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=768),
    )
    return str(result.embeddings[0].values)


def search(question, limit=3):
    vector = embed(f"task: search result | query: {question}")
    with connect() as conn:
        return conn.execute(
            "SELECT document_name, section, content FROM policy_chunks "
            "ORDER BY embedding <=> %s::vector LIMIT %s",
            (vector, limit),
        ).fetchall()