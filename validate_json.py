import json
from pathlib import Path
from typing import List

SCHEMA_QUOTES_KEYS = {"text", "author", "tags"}
SCHEMA_AUTHORS_KEYS = {"name", "born_date", "born_location", "description"}


def check_quotes(items: List[dict]):
    for i, it in enumerate(items, 1):
        assert SCHEMA_QUOTES_KEYS == set(it.keys()), f"quotes[{i}] wrong keys: {set(it.keys())}"
        assert isinstance(it["text"], str) and it["text"], f"quotes[{i}].text must be non-empty str"
        assert isinstance(it["author"], str) and it["author"], f"quotes[{i}].author must be non-empty str"
        assert isinstance(it["tags"], list), f"quotes[{i}].tags must be list"


def check_authors(items: List[dict]):
    for i, it in enumerate(items, 1):
        assert SCHEMA_AUTHORS_KEYS == set(it.keys()), f"authors[{i}] wrong keys: {set(it.keys())}"


if __name__ == "__main__":
    q = json.loads(Path("data/quotes.json").read_text(encoding="utf-8"))
    a = json.loads(Path("data/authors.json").read_text(encoding="utf-8"))
    check_quotes(q)
    check_authors(a)
    print("JSON structure looks OK ✔")

