import { useEffect, useState } from "react";
import { vnd } from "../lib/format";
import { downloadTxt, joinAccounts } from "../lib/exportAccounts";
import CopyButton from "./CopyButton";
import Icon from "./Icon";

export default function BuyModal({ product, onClose, onConfirm }) {
  const [raw, setRaw] = useState("1");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const qty = Number(raw);
  const valid = raw.trim() !== "" && Number.isInteger(qty) && qty >= 1 && qty <= product.in_stock;

  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape" && !busy) onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [busy, onClose]);

  const step = (d) => setRaw(String(Math.min(product.in_stock, Math.max(1, (Number(raw) || 0) + d))));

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
    <div className="fade-in fixed inset-0 z-20 flex items-end justify-center bg-ink/50 backdrop-blur-sm sm:items-center sm:p-4"
      onMouseDown={(e) => { if (e.target === e.currentTarget && !busy) onClose(); }}>
      <div role="dialog" aria-modal="true" aria-labelledby="buy-title" className="pop-in w-full max-w-md rounded-t-2xl bg-white p-6 shadow-2xl sm:rounded-2xl">
        <div className="mb-4 flex items-start justify-between gap-3">
          <h2 id="buy-title" className="text-lg font-bold">{product.name}</h2>
          <button onClick={onClose} aria-label="Đóng" className="rounded-lg p-1 text-mute hover:bg-fog hover:text-ink"><Icon name="close" className="h-5 w-5" /></button>
        </div>
        {result ? (
          <>
            <div className="mb-3 flex items-center gap-2 rounded-lg bg-leaf-50 px-3 py-2 text-sm font-medium text-leaf">
              <Icon name="check" className="h-5 w-5" />Mua thành công, đơn #{result.order_id}
            </div>
            <pre className="max-h-48 overflow-auto rounded-lg bg-fog p-3 font-mono text-sm">{joinAccounts(result.accounts)}</pre>
            <div className="mt-3 flex flex-wrap gap-2">
              <CopyButton text={joinAccounts(result.accounts)} label="Copy tất cả" />
              <button type="button" onClick={() => downloadTxt(`don-${result.order_id}.txt`, joinAccounts(result.accounts))}
                className="inline-flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-sm font-medium hover:border-cobalt hover:text-cobalt">
                <Icon name="download" />Tải xuống .txt
              </button>
              <button onClick={onClose} className="ml-auto rounded-lg bg-ink px-4 py-1.5 text-sm font-semibold text-white">Đóng</button>
            </div>
          </>
        ) : (
          <>
            <p className="tabular text-sm text-mute">Giá {vnd(product.price)} · còn {product.in_stock} tài khoản</p>
            <label htmlFor="qty" className="mt-4 block text-sm font-medium">Số lượng</label>
            <div className="mt-1 flex items-stretch gap-2">
              <button type="button" aria-label="Giảm" onClick={() => step(-1)} className="rounded-lg border border-line px-3 hover:border-cobalt"><Icon name="minus" /></button>
              <input id="qty" type="number" min="1" max={product.in_stock} value={raw} onChange={(e) => setRaw(e.target.value)}
                className="tabular min-w-0 flex-1 rounded-lg border border-line py-2.5 text-center text-lg font-semibold [appearance:textfield] [&::-webkit-inner-spin-button]:appearance-none" />
              <button type="button" aria-label="Tăng" onClick={() => step(1)} className="rounded-lg border border-line px-3 hover:border-cobalt"><Icon name="plus" /></button>
            </div>
            <div className="mt-2 flex gap-2">
              {[1, 5, 10, 50].filter((n) => n <= product.in_stock).map((n) => (
                <button key={n} type="button" onClick={() => setRaw(String(n))}
                  className={`tabular rounded-full border px-3 py-0.5 text-xs font-medium ${qty === n ? "border-cobalt bg-cobalt-50 text-cobalt" : "border-line text-mute hover:border-cobalt"}`}>{n}</button>
              ))}
            </div>
            <div className="mt-5 flex items-baseline justify-between border-t border-line pt-4">
              <span className="text-mute">Tổng</span>
              <b data-testid="total" className="tabular text-2xl text-cobalt">{valid ? vnd(product.price * qty) : "—"}</b>
            </div>
            {error && <p role="alert" className="mt-3 rounded-lg bg-rose/10 px-3 py-2 text-sm text-rose">{error}</p>}
            <div className="mt-5 flex gap-2">
              <button onClick={onClose} className="rounded-lg border border-line px-4 py-2.5 font-medium hover:bg-fog">Hủy</button>
              <button disabled={!valid || busy} onClick={confirm}
                className="flex-1 rounded-lg bg-cobalt py-2.5 font-semibold text-white transition hover:bg-cobalt-700 active:scale-[.98] disabled:bg-line disabled:text-mute">
                {busy ? "Đang xử lý…" : "Xác nhận mua"}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
