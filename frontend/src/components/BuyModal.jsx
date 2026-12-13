import { useState } from "react";
import { vnd } from "../lib/format";

export default function BuyModal({ product, onClose, onConfirm }) {
  const [raw, setRaw] = useState("1");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const qty = Number(raw);
  const valid = raw.trim() !== "" && Number.isInteger(qty) && qty >= 1 && qty <= product.in_stock;

  async function confirm() {
    setBusy(true);
    setError("");
    try {
      setResult(await onConfirm(qty));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-10 flex items-center justify-center bg-black/50 p-4">
      <div className="w-full max-w-md rounded-lg bg-white p-5 shadow-xl">
        <h2 className="mb-3 text-lg font-semibold">{product.name}</h2>
        {result ? (
          <>
            <p className="mb-2 text-green-700">Mua thành công, đơn #{result.order_id}</p>
            <textarea readOnly className="h-32 w-full rounded border p-2 font-mono text-sm" value={result.accounts.join("\n")} />
          </>
        ) : (
          <>
            <label className="mb-1 block text-sm" htmlFor="qty">Số lượng</label>
            <input id="qty" type="number" min="1" max={product.in_stock} value={raw} onChange={(e) => setRaw(e.target.value)}
              className="w-full rounded border p-2" />
            <p className="mt-1 text-xs text-gray-500">Còn {product.in_stock} · Giá {vnd(product.price)}</p>
            <p className="mt-3 text-lg">Tổng: <b data-testid="total">{valid ? vnd(product.price * qty) : "—"}</b></p>
            {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
          </>
        )}
        <div className="mt-4 flex justify-end gap-2">
          <button className="rounded border px-3 py-1.5" onClick={onClose}>{result ? "Đóng" : "Hủy"}</button>
          {!result && (
            <button className="rounded bg-blue-600 px-3 py-1.5 text-white disabled:opacity-40" disabled={!valid || busy} onClick={confirm}>
              Xác nhận mua
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
