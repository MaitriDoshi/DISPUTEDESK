import json
from pathlib import Path

from dotenv import load_dotenv

from app.workflow import open_graph

load_dotenv()
run = {"configurable": {"thread_id": "saved-example:1"}}
with open_graph() as graph:
    state = graph.invoke({"case_id": 1, "visitor": "savedexample1"}, run)

keys = ("category", "recommendation", "reason", "policy", "draft", "warnings")
example = {"label": "Saved example: recorded earlier, no live AI"}
example.update({key: state[key] for key in keys})
Path("app/saved_example.json").write_text(
    json.dumps(example, indent=2), encoding="utf-8")
print(example["draft"])