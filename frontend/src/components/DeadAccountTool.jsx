import { useState } from "react";
import { request } from "../api";
import { vnd } from "../lib/format";

const LABEL = {
  refunded: (r) => `Đã hoàn ${vnd(r.refunded)}`,
  already_refunded: () => "Đã hoàn trước đó",
  not_sold: () => "Chưa bán, không hoàn",
  not_found: () => "Không tìm thấy",
};

export default function DeadAccountTool({ onDone }) {
  const [text, setText] = useState("");
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!window.confirm("Hoàn tiền cho khách có các tài khoản này? Không thể hoàn tác.")) return;
    setBusy(true);
    setError("");
    try {
      setResults((await request("/admin/stock/dead-bulk", { method: "POST", body: { text } })).results);
      onDone?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-2 rounded-lg border bg-white p-4">
      <h2 className="font-semibold">Hoàn tiền tài khoản die</h2>
      <label className="block text-sm" htmlFor="dead-text">Tài khoản die (mỗi dòng một tài khoản)</label>
      <textarea id="dead-text" className="h-32 w-full rounded border p-2 font-mono text-sm" value={text} onChange={(e) => setText(e.target.value)} />
      <button className="rounded bg-red-600 px-4 py-1.5 text-white disabled:opacity-40" disabled={busy || !text.trim()}>Hoàn tiền</button>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {results && (
        <ul className="text-sm">
          {results.map((r) => <li key={r.line}><code>{r.line}</code> → {LABEL[r.status](r)}</li>)}
        </ul>
      )}
    </form>
  );
}
