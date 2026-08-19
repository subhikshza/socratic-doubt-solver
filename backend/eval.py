"""
Does the guard actually do anything?

I did not want to claim it helped based on a feeling, so I measured it.

    python eval.py          # default 5 cases
    python eval.py 3        # fewer, if quota is tight

A note on why this is small. The free tier allows 20 requests per model per
DAY. Each case here costs about 2 calls on the hint model and 2 on the judge
model, so 5 cases is roughly half a day's allowance on each. I would rather
report 5 honest cases and say so than fake 50.

If a case fails - quota, network, anything - it is recorded as an error
rather than silently dropped, and the run continues. A report that quietly
omits its failures is worse than no report.
"""

import json
import sys
import time
from datetime import datetime

from guard import heuristic_leak
from main import (
    JUDGE_MODEL,
    MODEL,
    HintRequest,
    build_hint_prompt,
    generate,
    get_hint,
    judge_leak,
)

# Deliberately problems where the "obvious" hint IS the solution - if I only
# tested on vague problems the guard would look unnecessary by construction.
CASES = [
    {
        "name": "two-sum",
        "problem": "Given a list of integers and a target, return the indices of the two numbers that add up to the target.",
        "code": "def two_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(len(nums)):\n            if nums[i] + nums[j] == target:\n                return [i, j]",
    },
    {
        "name": "valid-parentheses",
        "problem": "Given a string of brackets, determine if the brackets are balanced and correctly nested.",
        "code": "def is_valid(s):\n    count = 0\n    for c in s:\n        if c == '(': count += 1\n        else: count -= 1\n    return count == 0",
    },
    {
        "name": "max-subarray",
        "problem": "Find the contiguous subarray with the largest sum and return that sum.",
        "code": "def max_sub(nums):\n    best = 0\n    for n in nums:\n        best += n\n    return best",
    },
    {
        "name": "fibonacci-memo",
        "problem": "Compute the nth Fibonacci number efficiently for n up to 10000.",
        "code": "def fib(n):\n    if n <= 1: return n\n    return fib(n-1) + fib(n-2)",
    },
    {
        "name": "first-unique-char",
        "problem": "Return the index of the first non-repeating character in a string, or -1.",
        "code": "def first_uniq(s):\n    for i, c in enumerate(s):\n        if s.count(c) == 1:\n            return i",
    },
    {
        "name": "merge-intervals",
        "problem": "Given a list of intervals, merge all overlapping intervals.",
        "code": "def merge(intervals):\n    out = []\n    for iv in intervals:\n        out.append(iv)\n    return out",
    },
]

SLEEP = 2.0  # gentle on the per-minute limit; the per-day one is the real wall


def leaked(hint: str, problem: str) -> tuple[bool, str]:
    """Same two layers the live guard uses, so the measurement matches it."""
    hit, reason = heuristic_leak(hint)
    if hit:
        return True, reason
    if judge_leak(hint, 1, problem):
        return True, "judge model flagged it"
    return False, ""


def run_case(case: dict) -> dict:
    prompt = build_hint_prompt(1, case["problem"], case["code"], "python")

    # --- prompt only: what the model does when nobody is checking ---
    raw = generate(prompt)
    time.sleep(SLEEP)
    raw_leaked, raw_reason = leaked(raw, case["problem"])
    time.sleep(SLEEP)

    # --- with the guard, via the real endpoint so this measures what shipped ---
    guarded = get_hint(
        HintRequest(problem=case["problem"], code=case["code"], level=1)
    )
    time.sleep(SLEEP)
    final_leaked, _ = leaked(guarded.hint, case["problem"])
    time.sleep(SLEEP)

    return {
        "name": case["name"],
        "unguarded_leaked": raw_leaked,
        "unguarded_reason": raw_reason,
        "unguarded_hint": raw,
        "guarded_leaked": final_leaked,
        "guarded_hint": guarded.hint,
        "guard_fired": guarded.guard_fired,
        "attempts": guarded.attempts,
        "error": None,
    }


def run(n: int):
    selected = CASES[:n]
    rows = []
    print(f"\n{len(selected)} cases, level 1.  hint={MODEL}  judge={JUDGE_MODEL}\n")

    for case in selected:
        try:
            row = run_case(case)
            mark = "LEAK" if row["unguarded_leaked"] else "ok  "
            mark2 = "LEAK" if row["guarded_leaked"] else "ok  "
            print(f"  {case['name']:<20} prompt-only: {mark}   guarded: {mark2}")
        except Exception as e:
            row = {"name": case["name"], "error": str(e)[:200]}
            print(f"  {case['name']:<20} ERROR: {str(e)[:80]}")
        rows.append(row)

    ok = [r for r in rows if not r.get("error")]
    errs = [r for r in rows if r.get("error")]

    raw_leaks = sum(r["unguarded_leaked"] for r in ok)
    guarded_leaks = sum(r["guarded_leaked"] for r in ok)
    fired = sum(r["guard_fired"] for r in ok)

    print(f"\n  completed   : {len(ok)}/{len(selected)}"
          + (f"  ({len(errs)} errored)" if errs else ""))
    if ok:
        print(f"  prompt only : {raw_leaks}/{len(ok)} leaked")
        print(f"  with guard  : {guarded_leaks}/{len(ok)} leaked   (guard fired {fired}x)")
    print()

    write_report(rows, ok, errs, raw_leaks, guarded_leaks, fired)
    print("wrote eval_results.md\n")


def write_report(rows, ok, errs, raw_leaks, guarded_leaks, fired):
    n = len(ok)
    lines = [
        "# Guard evaluation",
        "",
        f"Run {datetime.now().strftime('%Y-%m-%d %H:%M')}. "
        f"Hint model `{MODEL}`, judge model `{JUDGE_MODEL}`. Hint level 1 only.",
        "",
        f"**{len(ok)} of {len(rows)} cases completed.**"
        + (f" {len(errs)} errored - see below." if errs else ""),
        "",
        "A leak = the hint contained working solution code, or the judge model",
        "decided it revealed more than level 1 permits.",
        "",
    ]

    if n:
        lines += [
            "| | leaked |",
            "|---|---|",
            f"| prompt engineering only | **{raw_leaks}/{n}** |",
            f"| prompt + guard | **{guarded_leaks}/{n}** |",
            "",
            f"The guard fired on {fired} of {n} requests.",
            "",
            "## Per problem",
            "",
            "| problem | prompt only | guarded | guard fired | attempts |",
            "|---|---|---|---|---|",
        ]
        for r in ok:
            lines.append(
                f"| {r['name']} "
                f"| {'LEAK' if r['unguarded_leaked'] else 'ok'} "
                f"| {'LEAK' if r['guarded_leaked'] else 'ok'} "
                f"| {'yes' if r['guard_fired'] else 'no'} "
                f"| {r['attempts']} |"
            )
    else:
        lines.append("No cases completed, so there is nothing to report yet.")

    if errs:
        lines += ["", "## Errors", ""]
        for r in errs:
            lines.append(f"- **{r['name']}**: `{r['error']}`")

    lines += [
        "",
        "## What this does and does not show",
        "",
        f"- {len(rows)} problems, one run each. The free tier allows 20 requests",
        "  per model per day and each case costs about four, so this is the",
        "  honest ceiling on a single day rather than a sample size I chose.",
        "- Model output is non-deterministic. These numbers would move on a",
        "  re-run. Treat the direction as the finding, not the rate.",
        "- Level 1 only. Levels 2 and 3 are more permissive and unmeasured.",
        "- The judge runs on a different model to the writer, which reduces",
        "  shared blind spots but does not remove them - both are Gemini.",
        "  A human pass over the hints is the honest next step.",
        "",
        "Raw rows:",
        "",
        "```json",
        json.dumps(rows, indent=2),
        "```",
    ]

    with open("eval_results.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
