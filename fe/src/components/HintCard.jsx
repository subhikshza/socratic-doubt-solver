const LEVEL_LABEL = {
  1: "Nudge",
  2: "Concept",
  3: "Plan",
};

const LEVEL_STYLE = {
  1: "border-sky-300 bg-sky-50",
  2: "border-amber-300 bg-amber-50",
  3: "border-violet-300 bg-violet-50",
};

export default function HintCard({ hint }) {
  return (
    <div className={`rounded-lg border p-4 ${LEVEL_STYLE[hint.level]}`}>
      <div className="mb-2 flex items-center gap-2">
        <span className="rounded bg-white/70 px-2 py-0.5 text-xs font-semibold uppercase tracking-wide text-slate-700">
          Hint {hint.level} &middot; {LEVEL_LABEL[hint.level]}
        </span>

        {/* The guard badge is shown, not hidden. If the mentor had to be
            told off for nearly giving the answer away, the student should
            see that happened - it is the most interesting thing the app
            does. */}
        {hint.cached && (
          <span
            className="rounded bg-slate-200 px-2 py-0.5 text-xs font-medium text-slate-600"
            title="Served from the local cache - no API call was made"
          >
            cached
          </span>
        )}

        {hint.guard_fired && (
          <span
            className="rounded bg-rose-100 px-2 py-0.5 text-xs font-medium text-rose-700"
            title={hint.guard_reason}
          >
            guard caught a leak &middot; {hint.attempts} attempts
          </span>
        )}
      </div>

      <p className="whitespace-pre-wrap text-slate-800">{hint.hint}</p>
    </div>
  );
}
