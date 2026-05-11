import { useState } from "react";
import { runSearch, type SearchResult } from "../api";

export function SearchPage() {
  const [q, setQ] = useState("");
  const [limit, setLimit] = useState(8);
  const [loading, setLoading] = useState(false);
  const [res, setRes] = useState<SearchResult | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    if (!q.trim()) {
      setErr("Введіть запит");
      return;
    }
    setLoading(true);
    try {
      const r = await runSearch(q, limit, undefined);
      setRes(r);
    } catch (c: unknown) {
      if (c && typeof c === "object" && "message" in c) {
        setErr(String((c as { message?: string }).message));
      } else {
        setErr("Помилка мережі / API");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <section>
      <div className="card">
        <h2>Запит (природна мова)</h2>
        <form onSubmit={submit}>
          <div>
            <label htmlFor="q">Пошуковий рядок</label>
            <textarea
              id="q"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              rows={2}
            />
          </div>
          <div className="row">
            <label>
              K результатів
              <input
                type="number"
                min={1}
                max={50}
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value) || 8)}
              />
            </label>
            <button type="submit" disabled={loading}>
              {loading ? "…" : "Шукати"}
            </button>
          </div>
        </form>
        {err && <p className="muted" style={{ color: "#b91c1c" }}>{err}</p>}
      </div>
      {res && res.results.length === 0 && (
        <p className="muted">Нічого не знайдено. Завантажте документи в розділі &quot;Документи&quot;.</p>
      )}
      {res && res.results.length > 0 && (
        <div className="card">
          {res.answer && (
            <>
              <h2>Коротка відповідь</h2>
              <p>{res.answer}</p>
              {!res.grounded && (
                <p className="muted">Відповідь не підтверджена контекстом достатньо.</p>
              )}
            </>
          )}
          <h2>Релевантні уривки</h2>
          <p className="muted">запит: {res.query}</p>
          <ol className="hits">
            {res.results.map((h, i) => (
              <li key={i}>
                <div>
                  <span className="score">score: {h.score.toFixed(4)}</span>
                </div>
                <div>
                  <strong>{h.filename}</strong> (чанк #{h.chunk_index + 1})
                </div>
                <p>{h.snippet}</p>
              </li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}
