const BASE = "http://localhost:8000";

export async function fetchHint({ problem, code, language, level, useGuard }) {
  const res = await fetch(`${BASE}/api/hint`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ problem, code, language, level, use_guard: useGuard }),
  });

  if (!res.ok) {
    // FastAPI puts validation errors in `detail`, which can be a string or
    // an array of objects. Reading .detail blindly renders "[object Object]"
    // in the UI, which I hit and had to fix.
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") msg = body.detail;
      else if (Array.isArray(body.detail)) msg = body.detail[0]?.msg ?? msg;
    } catch {
      /* response wasn't JSON, keep the generic message */
    }
    throw new Error(msg);
  }

  return res.json();
}
