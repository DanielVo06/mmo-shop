import { useEffect, useState } from "react";
import { request } from "../api";
import { vnd } from "../lib/format";
import { downloadTxt, joinAccounts } from "../lib/exportAccounts";

export default function Orders() {
  const [orders, setOrders] = useState(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(null);

  useEffect(() => { request("/orders").then(setOrders).catch((e) => setError(e.message)); }, []);

  async function copy(o) {
    await navigator.clipboard.writeText(joinAccounts(o.accounts));
    setCopied(o.id);
    setTimeout(() => setCopied(null), 1500);
  }

  if (error) return <p className="text-red-600">{error}</p>;
  if (!orders) return <p>Đang tải...</p>;
  if (!orders.length) return <p className="text-gray-500">Bạn chưa mua đơn nào.</p>;
  return (
    <div className="space-y-4">
      {orders.map((o) => (
        <section key={o.id} className="rounded-lg border bg-white p-4">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div><b>#{o.id} · {o.product_name}</b> · {o.quantity} tài khoản · {vnd(o.total)} · <span className="text-gray-500">{new Date(o.created_at + "Z").toLocaleString("vi-VN")}</span></div>
            <div className="flex gap-2">
              <button className="rounded border px-3 py-1 text-sm" onClick={() => copy(o)}>{copied === o.id ? "Đã copy" : "Copy tất cả"}</button>
              <button className="rounded border px-3 py-1 text-sm" onClick={() => downloadTxt(`don-${o.id}.txt`, joinAccounts(o.accounts))}>Tải xuống .txt</button>
            </div>
          </div>
          <pre className="max-h-48 overflow-auto rounded bg-gray-50 p-2 text-sm">{joinAccounts(o.accounts)}</pre>
        </section>
      ))}
    </div>
  );
}
