import { useCallback, useEffect, useState } from "react";
import {
  client,
  type Document,
  deleteDocument,
  fetchDocuments,
} from "../api";

const statusClass = (s: string) => {
  if (s === "completed") return "ok";
  if (s === "failed") return "fail";
  return "pend";
};

export function DocumentsPage() {
  const [list, setList] = useState<Document[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [upBusy, setUpBusy] = useState(false);

  const load = useCallback(async () => {
    setErr(null);
    setBusy(true);
    try {
      setList(await fetchDocuments());
    } catch {
      setErr("Не вдалося отримати список. Переконайтесь, що API запущений.");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    void load();
    const id = setInterval(() => {
      void load();
    }, 4000);
    return () => clearInterval(id);
  }, [load]);

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (!f) return;
    setUpBusy(true);
    setErr(null);
    const fd = new FormData();
    fd.append("file", f);
    try {
      await client.post("/v1/documents", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      await load();
    } catch (c: unknown) {
      setErr("Помилка завантаження (формат / ліміт розміру).");
    } finally {
      setUpBusy(false);
    }
  };

  const onDelete = async (id: string) => {
    if (!confirm("Видалити документ і вектори?")) return;
    try {
      await deleteDocument(id);
      await load();
    } catch {
      setErr("Помилка видалення");
    }
  };

  return (
    <section>
      <div className="card">
        <h2>Новий документ</h2>
        <p className="muted">.pdf, .docx, .txt, .md — до 50 МБ (налаштовано на бекенді).</p>
        <div className="row">
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={onFile}
            disabled={upBusy}
          />
        </div>
        {upBusy && <p className="muted">завантаження…</p>}
        {err && <p className="muted" style={{ color: "#b91c1c" }}>{err}</p>}
        <p className="muted" style={{ marginTop: 8 }}>
          <button type="button" className="secondary" onClick={() => void load()}>
            Оновити
          </button>{" "}
          {busy && "…"}
        </p>
      </div>
      <div className="card">
        <h2>Корпус</h2>
        {list.length === 0 && <p className="muted">Поки порожньо.</p>}
        {list.length > 0 && (
          <table className="doc-list">
            <thead>
              <tr>
                <th>Назва</th>
                <th>Статус</th>
                <th>Чанки</th>
                <th>Дія</th>
              </tr>
            </thead>
            <tbody>
              {list.map((d) => (
                <tr key={d.id}>
                  <td>
                    {d.filename}
                    {d.error_message && (
                      <div className="muted" style={{ marginTop: 4 }}>
                        {d.error_message}
                      </div>
                    )}
                  </td>
                  <td>
                    <span className={`badge ${statusClass(d.status)}`}>
                      {d.status}
                    </span>
                  </td>
                  <td>{d.chunk_count}</td>
                  <td>
                    <button
                      type="button"
                      className="danger"
                      onClick={() => onDelete(d.id)}
                    >
                      Видалити
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
