"""
The leak guard.

This is the part of the app that actually matters. Everything else is a form
and a text box.

Two layers, cheap one first:

  Layer 1 - a regex/heuristic check. Free, instant, catches the obvious case
            where the model dumps a fenced code block. Roughly 70% of leaks
            in my testing were exactly this.
  Layer 2 - a second model call that judges the hint against the level's
            rules. Costs a call, so it only runs if layer 1 passed.

Why two layers instead of just the model judge: the judge costs latency on
every single hint, and the most common failure is trivially detectable with
a string check. Cheap filter first is the standard shape.
"""

import re

# A fenced code block with real content in it. Backticks alone are fine -
# a mentor saying "your `i` variable" is not a leak.
FENCED_BLOCK = re.compile(r"```[\s\S]{40,}?```")

# Structural code that only appears in a real solution, not in prose.
SOLUTION_SHAPES = [
    re.compile(r"\bfor\s+\w+\s+in\s+\w+\s*:"),      # python for loop
    re.compile(r"\bwhile\s+.+:\s*$", re.MULTILINE),  # python while
    re.compile(r"\bdef\s+\w+\s*\("),                  # function definition
    re.compile(r"\breturn\s+\w+"),                    # return statement
    re.compile(r"\bfor\s*\(.+;.+;.+\)"),              # C-style for
]

MAX_CODE_LINES = 2


def heuristic_leak(hint: str) -> tuple[bool, str]:
    """Layer 1. Returns (leaked, reason)."""
    if FENCED_BLOCK.search(hint):
        return True, "contained a fenced code block"

    hits = [p.pattern for p in SOLUTION_SHAPES if p.search(hint)]
    if len(hits) >= 2:
        return True, f"contained {len(hits)} code-shaped constructs"

    # Count lines that look like indented code rather than prose.
    code_lines = [
        ln for ln in hint.splitlines()
        if ln.startswith(("    ", "\t")) and ln.strip()
    ]
    if len(code_lines) > MAX_CODE_LINES:
        return True, f"contained {len(code_lines)} lines of indented code"

    return False, ""


def strip_code(hint: str) -> str:
    """
    Last resort. If two generations both leaked, we do not send a third
    request - we just remove the code and ship the prose.

    A slightly awkward hint is a much better failure mode than handing the
    student the answer, which is the one thing this app promises not to do.
    """
    cleaned = FENCED_BLOCK.sub("[code removed - work it out yourself!]", hint)
    kept = [
        ln for ln in cleaned.splitlines()
        if not (ln.startswith(("    ", "\t")) and ln.strip())
    ]
    return "\n".join(kept).strip()
