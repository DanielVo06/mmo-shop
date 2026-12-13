import { useEffect, useState } from "react";
import { request } from "../api";
import { vnd } from "../lib/format";

export default function Dashboard({ refreshKey }) {
  const [d, setD] = useState(null);
  useEffect(() => { request("/admin/dashboard").then(setD).catch(() => {}); }, [refreshKey]);
  if (!d) return null;
  return (
    <div className="grid gap-3 md:grid-cols-3">
      <div className="rounded-lg border bg-white p-4"><div className="text-sm text-gray-500">Doanh thu hôm nay</div><div className="text-xl font-semibold">{vnd(d.revenue_today)}</div></div>
      <div className="rounded-lg border bg-white p-4"><div className="text-sm text-gray-500">Tổng số dư khách đang giữ</div><div className="text-xl font-semibold">{vnd(d.total_user_balance)}</div></div>
      <div className="rounded-lg border bg-white p-4">
        <div className="text-sm text-gray-500">Sắp hết hàng</div>
        {d.low_stock.length === 0 ? <div>Không có</div> : (
          <ul className="text-sm">{d.low_stock.map((p) => <li key={p.product_id}>{p.name}: còn <b>{p.in_stock}</b></li>)}</ul>
        )}
      </div>
    </div>
  );
}
