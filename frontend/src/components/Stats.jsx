import { useEffect, useState } from "react";
import { request } from "../api";
import { vnd } from "../lib/format";

const sum = (rows, k) => rows.reduce((a, r) => a + r[k], 0);

export default function Stats() {
  const [days, setDays] = useState(30);
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => { request(`/admin/stats?days=${days}`).then(setRows).catch((e) => setError(e.message)); }, [days]);
  const max = Math.max(1, ...rows.map((r) => Math.abs(r.net)));
  const cards = [["Doanh thu ròng", "total-net", vnd(sum(rows, "net"))], ["Tiền bán", "total-sales", vnd(sum(rows, "sales"))], ["Tiền hoàn", "total-refunds", vnd(sum(rows, "refunds"))],
    ["Tiền khách nạp", "total-topups", vnd(sum(rows, "topups"))], ["Số đơn", "total-orders", String(sum(rows, "orders"))]];

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 text-sm">
        <span>Khoảng thời gian:</span>
        {[7, 30, 90].map((d) => <button key={d} onClick={() => setDays(d)} className={`rounded-full border px-3 py-1 ${d === days ? "bg-blue-600 text-white" : "bg-white"}`}>{d} ngày</button>)}
      </div>
      {error && <p className="text-red-600">{error}</p>}
      <div className="grid gap-3 md:grid-cols-5">
        {cards.map(([label, id, value]) => <div key={id} className="rounded-lg border bg-white p-3"><div className="text-xs text-gray-500">{label}</div><div data-testid={id} className="text-lg font-semibold">{value}</div></div>)}
      </div>
      <div className="flex h-32 items-end gap-px rounded-lg border bg-white p-2" aria-label="Biểu đồ doanh thu ròng theo ngày">
        {rows.map((r) => <div key={r.date} title={`${r.date}: ${vnd(r.net)}`} className={`flex-1 ${r.net < 0 ? "bg-red-400" : "bg-blue-500"}`} style={{ height: `${Math.max(2, (Math.abs(r.net) / max) * 100)}%` }} />)}
      </div>
      <div className="max-h-96 overflow-auto rounded-lg border bg-white">
        <table className="w-full text-left text-sm">
          <thead className="sticky top-0 border-b bg-gray-50"><tr>{["Ngày", "Đơn", "Bán", "Hoàn", "Ròng", "Khách nạp"].map((h) => <th key={h} className="p-2">{h}</th>)}</tr></thead>
          <tbody>
            {[...rows].reverse().map((r) => (
              <tr key={r.date} data-testid="day-row" className="border-b">
                <td className="p-2">{r.date}</td><td className="p-2">{r.orders}</td><td className="p-2">{vnd(r.sales)}</td><td className="p-2">{vnd(r.refunds)}</td><td className="p-2 font-medium">{vnd(r.net)}</td><td className="p-2">{vnd(r.topups)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
