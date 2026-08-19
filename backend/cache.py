"""
A disk cache for model responses.

I did not plan this. I added it after hitting the free tier's real limit:
20 requests per day, per model. Not per minute - per day. With the guard
making two calls per hint, that is about ten hints before the app stops
working for 24 hours.

That is a hard constraint, so it changes the design:

  - The demo has to be repeatable. Recording a screencast where the third
    click returns a 429 is not a demo.
  - Re-asking the same question should be free. A student re-reading their
    hint is not new work.

Keyed on (problem, code, language, level, use_guard). Change any of those
and it is a genuinely different request. Stored as JSON on disk rather than
in memory so it survives the uvicorn --reload cycle, which fires constantly
during development.

Not an LRU, no expiry, no size cap. The whole file is a few KB per hundred
entries and this runs on one laptop. Adding eviction would be inventing a
problem I do not have.
"""

import hashlib
import json
from pathlib import Path

CACHE_FILE = Path(__file__).parent / ".hint_cache.json"


def _key(problem: str, code: str, language: str, level: int, use_guard: bool) -> str:
    raw = json.dumps(
        [problem.strip(), code.strip(), language, level, use_guard],
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _load() -> dict:
    if not CACHE_FILE.exists():
        return {}
    try:
        return json.loads(CACHE_FILE.read_text())
    except json.JSONDecodeError:
        # A half-written file should not take the whole app down. Losing the
        # cache costs quota; crashing on startup costs the demo.
        return {}


def get(problem: str, code: str, language: str, level: int, use_guard: bool):
    return _load().get(_key(problem, code, language, level, use_guard))


def put(problem: str, code: str, language: str, level: int, use_guard: bool, value: dict):
    data = _load()
    data[_key(problem, code, language, level, use_guard)] = value
    CACHE_FILE.write_text(json.dumps(data, indent=2))


def stats() -> dict:
    return {"entries": len(_load()), "file": str(CACHE_FILE)}
