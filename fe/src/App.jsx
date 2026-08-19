import { useState } from "react";
import { fetchHint } from "./api";
import HintCard from "./components/HintCard";

export default function App() {
  const [problem, setProblem] = useState("");
  const [code, setCode] = useState("");
  const [language, setLanguage] = useState("python");
  const [hints, setHints] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  // Ships in the UI rather than hidden behind a config flag. The guard is
  // the only interesting thing in this app, and you cannot see what it does
  // unless you can turn it off.
  const [useGuard, setUseGuard] = useState(true);

  const nextLevel = hints.length + 1;
  const exhausted = nextLevel > 3;

  async function handleHint() {
    setError("");
    setLoading(true);
    try {
      const hint = await fetchHint({
        problem, code, language, level: nextLevel, useGuard,
      });
      setHints((prev) => [...prev, hint]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function reset() {
    setHints([]);
    setError("");
  }

  return (
    <div className="min-h-screen bg-slate-100 p-6">
      <header className="mx-auto mb-6 max-w-5xl">
        <h1 className="text-2xl font-bold text-slate-900">Socratic Doubt Solver</h1>
        <p className="text-sm text-slate-600">
          It will not give you the answer. That is the whole point.
        </p>
      </header>

      <main className="mx-auto grid max-w-5xl gap-6 md:grid-cols-2">
        <section className="space-y-3">
          <label className="block">
            <span className="text-sm font-medium text-slate-700">The problem</span>
            <textarea
              className="mt-1 h-32 w-full rounded-lg border border-slate-300 p-3 text-sm"
              placeholder="Paste the question you are stuck on..."
              value={problem}
              onChange={(e) => setProblem(e.target.value)}
            />
          </label>

          <label className="block">
            <span className="text-sm font-medium text-slate-700">Your code so far</span>
            <textarea
              className="mt-1 h-56 w-full rounded-lg border border-slate-300 p-3 font-mono text-sm"
              placeholder="Paste what you have tried. Broken is fine - broken is useful."
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
          </label>

          <div className="flex items-center gap-3">
            <select
              className="rounded-lg border border-slate-300 p-2 text-sm"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              <option value="python">Python</option>
              <option value="java">Java</option>
              <option value="c++">C++</option>
              <option value="javascript">JavaScript</option>
            </select>

            <button
              onClick={handleHint}
              disabled={loading || exhausted || problem.trim().length < 10}
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-40"
            >
              {loading ? "Thinking..." : `Get hint ${Math.min(nextLevel, 3)}`}
            </button>

            {hints.length > 0 && (
              <button onClick={reset} className="text-sm text-slate-500 underline">
                start over
              </button>
            )}
          </div>

          <label className="flex items-center gap-2 rounded-lg border border-slate-300 bg-white p-3 text-sm">
            <input
              type="checkbox"
              checked={useGuard}
              onChange={(e) => setUseGuard(e.target.checked)}
            />
            <span className="font-medium text-slate-700">Leak guard</span>
            <span className="text-slate-500">
              {useGuard
                ? "on - hints are checked before you see them"
                : "off - you are seeing the raw model output"}
            </span>
          </label>

          {problem.trim().length > 0 && problem.trim().length < 10 && (
            <p className="text-xs text-slate-500">
              Give me a bit more of the problem first.
            </p>
          )}
        </section>

        <section className="space-y-3">
          {error && (
            <div className="rounded-lg border border-rose-300 bg-rose-50 p-3 text-sm text-rose-800">
              {error}
            </div>
          )}

          {hints.length === 0 && !error && (
            <div className="rounded-lg border border-dashed border-slate-300 p-6 text-sm text-slate-500">
              Hints appear here, one level at a time. Each one tells you a
              little more than the last.
            </div>
          )}

          {hints.map((h) => (
            <HintCard key={h.level} hint={h} />
          ))}

          {/* Deliberately not a "reveal the answer" button. See README. */}
          {exhausted && (
            <div className="rounded-lg border border-slate-300 bg-white p-4 text-sm text-slate-700">
              That is as far as I go. You have the plan now - go and write it.
              If it still breaks, paste the new version and start over; the
              hints will be about the new bug, not the old one.
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
