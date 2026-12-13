import { useState } from "react";
import { request } from "../api";

export default function StockImportForm({ products, onDone }) {
  const [productId, setProductId] = useState("");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setMsg("");
    try {
      const r = await request(`/admin/products/${productId}/stock`, { method: "POST", body: { text } });
      setMsg(`Đã thêm ${r.added} tài khoản, bỏ qua ${r.skipped_duplicate} dòng trùng`);
      setText("");
      onDone?.();
    } catch (err) {
      setMsg(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-2 rounded-lg border bg-white p-4">
      <h2 className="font-semibold">Nhập kho hàng loạt</h2>
      <label className="block text-sm" htmlFor="stock-product">Sản phẩm</label>
      <select id="stock-product" className="w-full rounded border p-2" value={productId} onChange={(e) => setProductId(e.target.value)}>
        <option value="">-- chọn --</option>
        {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
      </select>
      <label className="block text-sm" htmlFor="stock-text">Danh sách tài khoản</label>
      <textarea id="stock-text" className="h-40 w-full rounded border p-2 font-mono text-sm" placeholder="user|pass|2fa (mỗi dòng một tài khoản)" value={text} onChange={(e) => setText(e.target.value)} />
      <button className="rounded bg-blue-600 px-4 py-1.5 text-white disabled:opacity-40" disabled={busy || !productId || !text.trim()}>Nhập kho</button>
      {msg && <p className="text-sm">{msg}</p>}
    </form>
  );
}
