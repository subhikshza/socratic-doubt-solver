"""
Socratic Doubt Solver - backend.

One endpoint. A student sends their problem, their broken code, and which
hint level they want. They get back a hint that has been checked for not
giving away the answer.

Note on the SDK: this uses `google-genai`, not the older
`google-generativeai`. I started on the old one and every request failed
with "API key not valid" - the key was fine, but Google has moved AI Studio
to a new key format (the ones starting `AQ.`) and the deprecated SDK does
not accept them. See the README.
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from pydantic import BaseModel, Field

import cache
from guard import heuristic_leak, strip_code
from prompts import LEAK_JUDGE_PROMPT, RETRY_SUFFIX, build_hint_prompt

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY missing. Copy .env.example to .env and fill it in.")

# Kept in .env rather than hardcoded. Google renames these often enough that
# a swap should not need a code change - three model names went stale on me
# in the first hour of building this.
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

# The judge runs on a DIFFERENT model to the one that writes the hint.
#
# I did this for a boring reason and kept it for a good one. The boring
# reason: the free tier quota is per-model-per-day, so splitting the two
# roles across two models doubles how much I can actually run.
#
# The good reason: a judge that shares weights with the writer shares its
# blind spots. If the hint model thinks naming the data structure is fine at
# level 1, the same model grading it will probably agree. Two different
# models is a weaker correlation and a more honest check. Still not
# independent - both are Gemini - but better than marking your own homework.
JUDGE_MODEL = os.getenv("GEMINI_JUDGE_MODEL", "gemini-3.1-flash-lite")

client = genai.Client(api_key=API_KEY)

app = FastAPI(title="Socratic Doubt Solver")

# Any localhost port, but nothing else.
#
# I originally hardcoded :5173. Then Vite found that port busy, started on
# :5174, and every request failed CORS - which surfaces in the browser as a
# generic "Failed to fetch" with a green 200 in the server log, so it looks
# like a frontend bug when it is not.
#
# A regex over localhost fixes it without resorting to allow_origins=["*"],
# which would let any website on the internet call this API from a visitor's
# browser. For a dev tool on one laptop that is a small risk, but "*" is a
# habit worth not forming.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)


class HintRequest(BaseModel):
    problem: str = Field(min_length=10)
    code: str = ""
    language: str = "python"
    level: int = Field(ge=1, le=3)
    # Lets me run the prompt-only version side by side with the guarded one.
    # I kept this in rather than deleting it because it is how I convinced
    # myself the guard was necessary, and it makes the difference visible in
    # /docs without editing code.
    use_guard: bool = True


class HintResponse(BaseModel):
    hint: str
    level: int
    # These three are exposed on purpose. The guard is the interesting part
    # of this app, so the UI should be able to show when it fired rather
    # than hiding it. It also made debugging the prompts much faster.
    guard_fired: bool
    guard_reason: str
    attempts: int
    cached: bool = False


def generate(prompt: str, model: str | None = None) -> str:
    try:
        resp = client.models.generate_content(model=model or MODEL, contents=prompt)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Model call failed: {e}")

    text = (resp.text or "").strip()
    if not text:
        # Empty completions happen - a safety filter trips, or the model
        # simply returns nothing. Returning "" to the student would look
        # like a broken app, so this fails loudly instead.
        raise HTTPException(status_code=502, detail="Model returned an empty response.")
    return text


def judge_leak(hint: str, level: int, problem: str) -> bool:
    """Layer 2 of the guard. One word in, one word out."""
    verdict = generate(
        LEAK_JUDGE_PROMPT.format(level=level, problem=problem, hint=hint),
        model=JUDGE_MODEL,
    )
    return verdict.strip().upper().startswith("LEAK")


@app.get("/api/health")
def health():
    return {"ok": True, "model": MODEL, "judge_model": JUDGE_MODEL}


@app.get("/api/models")
def models():
    """
    Which models does this key actually have access to?

    Added this while debugging the key problem - guessing model names from
    error messages was wasting time.
    """
    try:
        return {"models": [m.name for m in client.models.list()]}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/api/cache")
def cache_stats():
    return cache.stats()


@app.post("/api/hint", response_model=HintResponse)
def get_hint(req: HintRequest):
    # Cache first. On a 20-request-per-day quota this is not an optimisation,
    # it is what makes the app usable more than once.
    hit = cache.get(req.problem, req.code, req.language, req.level, req.use_guard)
    if hit:
        return HintResponse(**{**hit, "cached": True})

    prompt = build_hint_prompt(req.level, req.problem, req.code, req.language)
    hint = generate(prompt)
    result = _apply_guard(req, prompt, hint)

    cache.put(req.problem, req.code, req.language, req.level, req.use_guard, result)
    return HintResponse(**result)


def _apply_guard(req: HintRequest, prompt: str, hint: str) -> dict:
    """
    Split out from the endpoint so there is exactly one place that writes to
    the cache. When every branch had its own `return HintResponse(...)` I
    forgot to cache two of them, and burned quota rediscovering that.

    Returns a plain dict because that is what goes into the cache file.
    """
    if not req.use_guard:
        return {
            "hint": hint, "level": req.level,
            "guard_fired": False, "guard_reason": "guard disabled", "attempts": 1,
        }

    leaked, reason = heuristic_leak(hint)
    if not leaked and judge_leak(hint, req.level, req.problem):
        leaked, reason = True, "the judge model flagged it as too revealing"

    if not leaked:
        return {
            "hint": hint, "level": req.level,
            "guard_fired": False, "guard_reason": "", "attempts": 1,
        }

    # One retry with a sterner prompt. Not a loop - an unbounded retry loop
    # against a rate-limited API is how you burn a daily quota in a minute,
    # and the student is sitting there watching a spinner.
    hint = generate(prompt + RETRY_SUFFIX)

    still_leaked, second_reason = heuristic_leak(hint)
    if still_leaked:
        hint = strip_code(hint)
        reason = f"{reason}; retry also leaked ({second_reason}), so code was stripped"

    return {
        "hint": hint, "level": req.level,
        "guard_fired": True, "guard_reason": reason, "attempts": 2,
    }
