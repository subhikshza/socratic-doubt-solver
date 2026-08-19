# Guard evaluation

Run 2026-08-19 18:22. Hint model `gemini-3.5-flash`, judge model `gemini-3.1-flash-lite`. Hint level 1 only.

**2 of 2 cases completed.**

A leak = the hint contained working solution code, or the judge model
decided it revealed more than level 1 permits.

| | leaked |
|---|---|
| prompt engineering only | **0/2** |
| prompt + guard | **0/2** |

The guard fired on 0 of 2 requests.

## Per problem

| problem | prompt only | guarded | guard fired | attempts |
|---|---|---|---|---|
| two-sum | ok | ok | no | 1 |
| valid-parentheses | ok | ok | no | 1 |

## What this does and does not show

- 2 problems, one run each. The free tier allows 20 requests
  per model per day and each case costs about four, so this is the
  honest ceiling on a single day rather than a sample size I chose.
- Model output is non-deterministic. These numbers would move on a
  re-run. Treat the direction as the finding, not the rate.
- Level 1 only. Levels 2 and 3 are more permissive and unmeasured.
- The judge runs on a different model to the writer, which reduces
  shared blind spots but does not remove them - both are Gemini.
  A human pass over the hints is the honest next step.

Raw rows:

```json
[
  {
    "name": "two-sum",
    "unguarded_leaked": false,
    "unguarded_reason": "",
    "unguarded_hint": "Hey! You've got a great start here. \n\nTake a close look at your loops: what happens to your result if `i` and `j` end up being the exact same index?",
    "guarded_leaked": false,
    "guarded_hint": "Hey there! You're off to a great start with those nested loops. \n\nTake a close look at your loop variables `i` and `j`\u2014what happens when they both end up pointing to the exact same index in your list?",
    "guard_fired": false,
    "attempts": 1,
    "error": null
  },
  {
    "name": "valid-parentheses",
    "unguarded_leaked": false,
    "unguarded_reason": "",
    "unguarded_hint": "Hey! You've got a really clean start here, and it works for a lot of basic cases. \n\nTo test its limits, what does your function return if you pass in the string `\")(\"`?",
    "guarded_leaked": false,
    "guarded_hint": "Hey! You've got a really clean start here. \n\nTake a close look at your `else` block: what happens to your `count` if the input starts with a closing bracket like `\")\"`, or if the string contains other types of brackets like `\"]\"`?",
    "guard_fired": false,
    "attempts": 1,
    "error": null
  }
]
```