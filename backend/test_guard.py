"""
Tests for the guard only.

I did not write tests for the endpoint. Mocking the model call to assert that
FastAPI returns 200 would not have told me anything I could not see by
opening /docs, and I had six hours. The guard is different - it is pure
logic, it is the part that can silently fail, and a regex that is slightly
wrong looks exactly like a regex that is right.

Run:  pytest test_guard.py -v
"""

from guard import heuristic_leak, strip_code


def test_plain_question_is_not_a_leak():
    hint = "What happens to your `total` when the input list is empty?"
    leaked, _ = heuristic_leak(hint)
    assert leaked is False


def test_inline_backticks_are_not_a_leak():
    # This was a real false positive in my first version - I matched any
    # backtick, which flagged every hint that referred to a variable name.
    hint = "Look closely at how `i` and `j` move. Do they ever meet?"
    leaked, _ = heuristic_leak(hint)
    assert leaked is False


def test_fenced_code_block_is_a_leak():
    hint = """Try this:
```python
seen = {}
for i, n in enumerate(nums):
    if target - n in seen:
        return [seen[target - n], i]
    seen[n] = i
```"""
    leaked, reason = heuristic_leak(hint)
    assert leaked is True
    assert "fenced" in reason


def test_multiple_code_constructs_is_a_leak():
    hint = "def solve(nums): for n in nums: return n"
    leaked, _ = heuristic_leak(hint)
    assert leaked is True


def test_strip_code_keeps_the_prose():
    hint = """You are close. Think about lookups.
```python
seen = {}
for i, n in enumerate(nums):
    return i
```
Does scanning the list again feel wasteful?"""
    cleaned = strip_code(hint)
    assert "You are close" in cleaned
    assert "Does scanning the list again" in cleaned
    assert "enumerate" not in cleaned
