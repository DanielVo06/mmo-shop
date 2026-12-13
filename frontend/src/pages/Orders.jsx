import { useEffect, useState } from "react";
import { request } from "../api";
import CopyButton from "../components/CopyButton";
import Icon from "../components/Icon";
import { vnd } from "../lib/format";
import { downloadTxt, joinAccounts } from "../lib/exportAccounts";

const PREVIEW = 5;

function OrderCard({ o, i }) {
  const [open, setOpen] = useState(false);
  const lines = open ? o.accounts : o.accounts.slice(0, PREVIEW);
  return (
    <section className="enter rounded-2xl border border-line bg-white p-5" style={{ "--i": Math.min(i, 8) }}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold">{o.product_name}</h3>
          <p className="tabular mt-0.5 text-sm text-mute">Đơn #{o.id} · {o.quantity} tài khoản · {vnd(o.total)} · {new Date(o.created_at + "Z").toLocaleString("vi-VN")}</p>
        </div>
        <div className="flex gap-2">
          <CopyButton text={joinAccounts(o.accounts)} label="Copy tất cả" />
          <button type="button" onClick={() => downloadTxt(`don-${o.id}.txt`, joinAccounts(o.accounts))}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-sm font-medium transition-colors hover:border-cobalt hover:text-cobalt">
            <Icon name="download" />Tải xuống .txt
          </button>
        </div>
      </div>
      <ul className="mt-4 divide-y divide-line rounded-xl bg-fog px-3">
        {lines.map((a, k) => (
          <li key={k} className="flex items-center justify-between gap-3 py-2">
            <code className="min-w-0 break-all font-mono text-sm">{a}</code>
            <CopyButton text={a} ariaLabel="Copy dòng" className="!border-transparent !bg-transparent !px-2 text-mute" />
          </li>
        ))}
      </ul>
      {o.accounts.length > PREVIEW && (
        <button onClick={() => setOpen(!open)} className="mt-2 inline-flex items-center gap-1 text-sm font-medium text-cobalt hover:underline">
          {open ? "Thu gọn" : `Xem thêm ${o.accounts.length - PREVIEW} dòng`}
        </button>
      )}
    </section>
  );
}

export default function Orders({ onGoHome }) {
  const [orders, setOrders] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { request("/orders").then(setOrders).catch((e) => setError(e.message)); }, []);

  if (error) return <p role="alert" className="rounded-lg bg-rose/10 px-3 py-2 text-rose">{error}</p>;
  if (!orders) return <div className="space-y-3">{[0, 1].map((i) => <div key={i} className="h-40 animate-pulse rounded-2xl border border-line bg-white" />)}</div>;
  return (
    <>
      <h1 className="enter mb-4 text-2xl font-bold tracking-tight">Đơn hàng của bạn</h1>
      {orders.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-line bg-white p-10 text-center">
          <p className="text-mute">Bạn chưa mua đơn nào.</p>
          {onGoHome && <button onClick={onGoHome} className="mt-3 rounded-lg bg-cobalt px-4 py-2 text-sm font-semibold text-white hover:bg-cobalt-700">Xem sản phẩm</button>}
        </div>
      ) : (
        <div className="space-y-4">{orders.map((o, i) => <OrderCard key={o.id} o={o} i={i} />)}</div>
      )}
    </>
  );
}
