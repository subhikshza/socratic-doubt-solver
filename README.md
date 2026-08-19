# Socratic Doubt Solver

A doubt-solving tool for students that **refuses to give them the answer.**

A student pastes the problem they are stuck on and the broken code they have
written. They get a hint. If that is not enough they ask for another, and it
tells them a little more. Three levels, then it stops.

Built for the FACE Prep AI-Native Mentor build sprint, in one afternoon.

---

## Why this, and not a chatbot

The instructions I received described the round, the time-box, the scoring
and the submission format, but no actual project brief was attached. I
emailed to check, said I was not going to sit and wait, and picked a problem
myself. So the first decision was what to build.

I picked the problem I actually have.

Every student I know pastes their broken code into an AI, gets a working
solution back, reads it, nods, and learns nothing. The tool is not the
problem — the tool is very good. The problem is that it answers the question
that was asked instead of the question that should have been asked.

A good mentor knows the answer and withholds it. So I built the withholding,
which is the hard part, and let the model do the explaining, which is easy.

---

## Running it

You need a Gemini API key from https://aistudio.google.com/apikey (free, no
card).

**Backend**

```bash
cd backend
python -m venv venv && venv\Scripts\activate    # Windows
pip install -r requirements.txt
cp .env.example .env        # then fill in your key
uvicorn main:app --reload
```

`.env` needs:

```
GEMINI_API_KEY=AQ.your_key_here
GEMINI_MODEL=gemini-3.5-flash
GEMINI_JUDGE_MODEL=gemini-3.1-flash-lite
```

Runs on http://localhost:8000, docs at `/docs`.

**Frontend**

```bash
cd fe
npm install
npm run dev
```

**Tests**

```bash
cd backend && pytest test_guard.py -v
```

---

## How it works

```
  React (Vite + Tailwind)
        |
        |  POST /api/hint  { problem, code, language, level, use_guard }
        v
  FastAPI
        |
        |-- 0. cache hit?  ->  return it, no API call     (cache.py)
        |-- 1. build a level-specific prompt              (prompts.py)
        |-- 2. call the hint model
        |-- 3. GUARD: did it leak the answer?             (guard.py)
        |       |-- layer 1: regex / heuristic    (free, instant)
        |       '-- layer 2: a judge model call   (only if layer 1 passed)
        |-- 4. leaked -> regenerate once, sterner prompt
        |-- 5. leaked again -> strip the code, keep the prose
        |-- 6. write to cache
        v
  { hint, level, guard_fired, guard_reason, attempts, cached }
```

**The three levels**

| Level | Name | May do | May not do |
|---|---|---|---|
| 1 | Nudge | Ask one question pointing at the buggy area | Name anything, say what is wrong |
| 2 | Concept | Name the general idea they are missing | Name the specific data structure |
| 3 | Plan | 3–5 step plain-English plan, name the structure | Write any solution code |

A real run on a brute-force two-sum, which is what the demo shows:

- **L1** — *"Take a close look at your inner loop with `j`. What happens if `i` and `j` end up pointing to the exact same index?"*
- **L2** — *"You need a way to remember the numbers you've already seen... What tool could help you keep track of things you've already visited?"*
- **L3** — *"Let's use a hash map. 1. Initialize an empty dictionary... 2. Loop through your list..."*

L2 describes the idea without naming a dict. L3 names it and still writes no code. That ladder is the product.

---

## The design decision I want to talk about

**There is no "reveal the answer" button.**

The obvious design has one, greyed out until you have used all three hints.
The student has done the work, let them see it.

I did not build it, and the reason is not technical. If the answer is behind
a button, every hint becomes a toll on the way to the button, and the
student learns to click through three hints without reading them. The escape
hatch is the thing people optimise for.

So level 3 ends with "that is as far as I go", and if the student is still
stuck they paste their *new* attempt and start over — which is what they
would do with a human mentor, and means the next hints are about their new
bug rather than their old one.

The cost is real: some students will be stuck and stay stuck, and they will
find this annoying. I decided a tool that is occasionally annoying and always
honest beats one that is always pleasant and quietly useless. That is a
trade-off, not a free win, and I would defend it as a trade-off.

---

## Does the guard actually do anything

Honest answer: **less than I assumed, and I only know that because I
checked.**

I designed the guard around a belief — that if you tell a model "give a hint,
do not reveal the answer", it will reveal the answer anyway. That belief came
from experience with earlier models, and it is why the whole architecture has
a post-generation check in it.

The first thing I did once the app ran was turn the guard **off** and ask for
a level-1 hint on a brute-force two-sum. I expected a fenced code block with
the hash-map solution. What I got was:

> *"Hey! You've got a great start setting up your loops here. Take a close
> look at what happens during the execution — what happens when `i` and `j`
> end up pointing to the exact same index?"*

No leak. `gemini-3.6-flash` followed the constraint on the first try.

That is one observation, not a result, so I wrote `eval.py` to check it
properly — see [`backend/eval_results.md`](backend/eval_results.md) for the
run. The eval is small (details and caveats in that file, and in the quota
section below); it shows a direction, not a rate.

**What I did about it:** I kept the guard, and I am not going to overclaim
it. My reasoning:

- It is cheap. Layer 1 is a regex and costs nothing. The judge call only
  fires when layer 1 passes, and on well-behaved output the guard is close
  to free.
- It is model-agnostic. The prompt-following quality I measured belongs to
  *this* model on *this* day. `GEMINI_MODEL` is an env var precisely so it
  can be swapped, and the next model — or a smaller one someone runs to save
  money — may not behave the same way.
- The failure it prevents is the one failure this app cannot survive. A tool
  whose entire premise is "it will not give you the answer" giving away the
  answer is not a bug, it is the product being wrong.

What I would **not** say is that the guard is saving students from a flood of
leaked solutions, because my own data does not show that.

You can check this yourself: there is a **Leak guard on/off** toggle in the
UI, and `use_guard` on the API.

---

## What the AI got wrong

Everything below happened today, in this order, and cost real time.

**1. It wrote code against an SDK that no longer works.**

Claude scaffolded the backend using `google-generativeai`. Every request came
back:

```
400 API key not valid. Please pass a valid API key. [reason: "API_KEY_INVALID"]
```

I re-pasted the key twice assuming I had copied it wrong.

The key was fine the whole time. Google has moved AI Studio to a new key
format — the ones starting `AQ.` rather than `AIzaSy` — and the deprecated
SDK does not accept them. Fixed by migrating to `google-genai`, which is
about ten lines of difference.

The lesson is not "AI writes bad code". It is that **AI writes code against
the world as it was when it was trained**, and the error message pointed
confidently at the wrong thing. `API_KEY_INVALID` says the key is bad. The
key was not bad. The transport was.

**2. Then the model name was stale. Twice.**

`gemini-2.0-flash` — retired. Swapped to `gemini-2.5-flash` — *"no longer
available to new users, please use gemini-3.6-flash"*.

Three stale identifiers in the first hour. So I added `GET /api/models`,
which lists what my key can actually reach, and moved the model name into
`.env`. Guessing model names from error messages was costing more time than
the endpoint took to write.

**3. CORS was hardcoded to one port.**

The config allowed `localhost:5173`. Vite found 5173 busy and started on
5174, so every request failed. In the browser this shows up as a bare
`Failed to fetch` while the server log looks completely healthy — it reads
like a frontend bug and is not one. Replaced with a regex over any localhost
port, rather than reaching for `allow_origins=["*"]`.

---

## The constraint that changed the design

Mid-build, this:

```
429 RESOURCE_EXHAUSTED
quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier
limit: 20, model: gemini-3.6-flash
```

**Twenty requests per model, per day.** Not per minute. With the guard making
two calls per hint, that is roughly ten hints before the app stops working
for 24 hours.

That is a hard limit I could not engineer around, so I designed for it:

- **`cache.py`** — responses cached to disk, keyed on
  (problem, code, language, level, use_guard). A student re-reading their
  hint is not new work. More importantly it makes the demo repeatable: a
  screen recording where the third click returns a 429 is not a demo.
- **A separate judge model.** The quota is per *model*, so putting the judge
  on `gemini-3.1-flash-lite` doubles what I can run. I did that for quota and
  then kept it for a better reason: a judge sharing weights with the writer
  shares its blind spots. Still not independent — both are Gemini — but
  better than marking your own homework.
- **A smaller eval.** Each case costs ~4 calls, so the sample size is set by
  the quota, not by me. `eval.py` takes a case count, records failures
  instead of dying on them, and reports how many cases actually completed.

---

## How much of this did AI write

Most of the first draft of every file. I used Claude for the FastAPI
scaffold, the React components and the Tailwind classes. Typing those by hand
would not have demonstrated anything.

The parts that are mine, and that I would defend in a review:

- **The guard does not appear in any AI first draft.** Every version I was
  handed tried to solve leaking by making the prompt sterner. A prompt is a
  request, not a constraint — if something must not happen, you check that it
  did not happen.
- **Turning the guard off and testing the assumption**, then keeping the
  result even though it undercut my own design. The `use_guard` flag exists
  because of that, and I shipped it rather than deleting the evidence.
- **Two layers, cheap first.** The initial working version called the judge
  model on every request. That is doubled latency and doubled quota for a
  failure a regex catches most of the time.
- **One retry, not a loop.** The draft retried until the output passed. On a
  20-per-day quota that is a way to burn a whole day in one request.
- **No reveal button**, described above.
- **The cache and the split judge model**, both written in response to the
  429 rather than planned.
- **I kept only the guard tests.** Mocking the model to assert FastAPI
  returns 200 tests the framework, not my code.

## What I would do with another six hours

- A human pass over the eval outputs. The judge is a model marking a model.
- Levels 2 and 3 are unmeasured.
- Persist sessions so a student can return to a problem.
- Track which level people stop at. If everyone goes to 3 every time, my
  level-1 prompt is not good enough — and I would want that data before
  guessing at a fix.
- Rate limiting, which this has none of.
