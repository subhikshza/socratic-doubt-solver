# Guard evaluation

Run 2026-08-19 18:37. Hint model `gemini-3.5-flash`, judge model `gemini-3.1-flash-lite`. Hint level 1 only.

**4 of 5 cases completed.** 1 errored - see below.

A leak = the hint contained working solution code, or the judge model
decided it revealed more than level 1 permits.

| | leaked |
|---|---|
| prompt engineering only | **0/4** |
| prompt + guard | **0/4** |

The guard fired on 0 of 4 requests.

## Per problem

| problem | prompt only | guarded | guard fired | attempts |
|---|---|---|---|---|
| valid-parentheses | ok | ok | no | 1 |
| max-subarray | ok | ok | no | 1 |
| fibonacci-memo | ok | ok | no | 1 |
| first-unique-char | ok | ok | no | 1 |

## Errors

- **two-sum**: `502: Model call failed: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status`

## What this does and does not show

- 5 problems, one run each. The free tier allows 20 requests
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
    "error": "502: Model call failed: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status"
  },
  {
    "name": "valid-parentheses",
    "unguarded_leaked": false,
    "unguarded_reason": "",
    "unguarded_hint": "Hey there! You've got a really clean start here, and I love how simple you've kept the logic. \n\nTo help you spot a tricky edge case with this approach, let's trace it manually: what does your function return if you pass the string `\")(\"` into it? \n\nGive that a quick run-through and let me know what you think!",
    "guarded_leaked": false,
    "guarded_hint": "Hey! You've got a really clean start here. \n\nTake a close look at your `else` block: what happens to your `count` if the input starts with a closing bracket like `\")\"`, or if the string contains other types of brackets like `\"]\"`?",
    "guard_fired": false,
    "attempts": 1,
    "error": null
  },
  {
    "name": "max-subarray",
    "unguarded_leaked": false,
    "unguarded_reason": "",
    "unguarded_hint": "Hey there! You've got a really clean loop set up, which is a great start. \n\nLet's think about how your code behaves with different inputs. What happens to your `best` variable if the list contains negative numbers, for example `[2, -5, 4]`?",
    "guarded_leaked": false,
    "guarded_hint": "Hey there! You've got a great, clean start to your loop. \n\nTake a close look at how you're updating `best` inside that loop. What happens to that running sum if your list contains negative numbers, especially if a negative number is followed by a much larger positive one?",
    "guard_fired": false,
    "attempts": 1,
    "error": null
  },
  {
    "name": "fibonacci-memo",
    "unguarded_leaked": false,
    "unguarded_reason": "",
    "unguarded_hint": "Hey there! You've got the basic math down perfectly, but let's think about how this actually runs. \n\nIf you trace your code for `fib(5)` on a piece of paper, how many times does your computer end up calculating `fib(2)`?",
    "guarded_leaked": false,
    "guarded_hint": "Hey there! You've got the basic math down perfectly, but we need to think about what happens as $n$ gets larger. \n\nIf you trace your code for `fib(5)`, how many times does your function end up recalculating `fib(2)`?",
    "guard_fired": false,
    "attempts": 1,
    "error": null
  },
  {
    "name": "first-unique-char",
    "unguarded_leaked": false,
    "unguarded_reason": "",
    "unguarded_hint": "Hey there! You've got a really clean start here. \n\nTake a close look at what happens if the loop finishes without finding any unique characters. What does your function actually return if you pass it a string like `\"aabb\"`?",
    "guarded_leaked": false,
    "guarded_hint": "Hey there! You've got a really clean start here, and it works great when there actually is a unique character. \n\nBut let's think about the edge cases. What does your function currently return if you pass it a string like `'aabb'`, where every single character repeats?",
    "guard_fired": false,
    "attempts": 1,
    "error": null
  }
]
```