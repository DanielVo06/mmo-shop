import { useCallback, useEffect, useState } from "react";
import { request } from "../api";
import { vnd } from "../lib/format";

const TYPE = { topup: "Nạp tiền", purchase: "Mua hàng", refund: "Hoàn tiền", adjust: "Điều chỉnh" };

export default function UserManager() {
  const [q, setQ] = useState("");
  const [users, setUsers] = useState([]);
  const [detail, setDetail] = useState(null);
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  const [msg, setMsg] = useState("");

  const search = useCallback((term) => request(`/admin/users?q=${encodeURIComponent(term)}&limit=50`).then(setUsers).catch((e) => setMsg(e.message)), []);
  useEffect(() => { search(""); }, [search]);
  const open = (id) => request(`/admin/users/${id}`).then((d) => { setDetail(d); setMsg(""); }).catch((e) => setMsg(e.message));

  async function adjust(e) {
    e.preventDefault();
    const n = Number(amount);
    if (!window.confirm(`${n > 0 ? "Cộng" : "Trừ"} ${vnd(Math.abs(n))} cho ${detail.user.email}?`)) return;
    try {
      const r = await request(`/admin/users/${detail.user.id}/adjust`, { method: "POST", body: { amount: n, note } });
      setMsg(`Xong. Số dư mới: ${vnd(r.balance)}`);
      setAmount(""); setNote("");
      open(detail.user.id); search(q);
    } catch (err) { setMsg(err.message); }
  }

  async function toggleActive() {
    const next = !detail.user.is_active;
    if (!window.confirm(next ? "Mở khóa tài khoản này?" : "Khóa tài khoản này? Khách sẽ không đăng nhập hay mua hàng được.")) return;
    try {
      await request(`/admin/users/${detail.user.id}/active`, { method: "POST", body: { active: next } });
      open(detail.user.id); search(q);
    } catch (err) { setMsg(err.message); }
  }

  return (
    <div className="space-y-4">
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); search(q); }}>
        <input className="flex-1 rounded border p-2" placeholder="Tìm theo email" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="rounded bg-blue-600 px-4 text-white">Tìm</button>
      </form>
      <div className="overflow-x-auto rounded-lg border bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b bg-gray-50"><tr>{["ID", "Email", "Số dư", "Quyền", "Trạng thái", ""].map((h) => <th key={h} className="p-2">{h}</th>)}</tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-b">
                <td className="p-2">{u.id}</td><td className="p-2">{u.email}</td><td className="p-2">{vnd(u.balance)}</td><td className="p-2">{u.role}</td>
                <td className="p-2">{u.is_active ? "Hoạt động" : <b className="text-red-600">Đã khóa</b>}</td>
                <td className="p-2"><button className="rounded border px-3 py-1" onClick={() => open(u.id)}>Chi tiết</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {msg && <p className="text-sm">{msg}</p>}
      {detail && (
        <section className="space-y-3 rounded-lg border bg-white p-4">
          <h2 className="font-semibold">{detail.user.email} · Số dư {vnd(detail.user.balance)}</h2>
          <form onSubmit={adjust} className="grid gap-2 md:grid-cols-[1fr_2fr_auto]">
            <label className="text-sm">Số tiền (âm để trừ)<input type="number" className="mt-1 w-full rounded border p-2" value={amount} onChange={(e) => setAmount(e.target.value)} /></label>
            <label className="text-sm">Lý do<input className="mt-1 w-full rounded border p-2" value={note} onChange={(e) => setNote(e.target.value)} /></label>
            <button className="self-end rounded bg-blue-600 px-4 py-2 text-white disabled:opacity-40" disabled={!Number(amount) || !note.trim()}>Điều chỉnh</button>
          </form>
          <button className="rounded border px-3 py-1 text-sm" onClick={toggleActive}>{detail.user.is_active ? "Khóa tài khoản" : "Mở khóa tài khoản"}</button>
          <table className="w-full text-sm">
            <thead className="border-b text-left"><tr><th className="p-1">Loại</th><th className="p-1">Số tiền</th><th className="p-1">Số dư sau</th><th className="p-1">Ghi chú</th><th className="p-1">Thời gian</th></tr></thead>
            <tbody>
              {detail.transactions.map((t) => (
                <tr key={t.id} className="border-b">
                  <td className="p-1">{TYPE[t.type] ?? t.type}</td>
                  <td className={`p-1 ${t.amount < 0 ? "text-red-600" : "text-green-700"}`}>{t.amount > 0 ? "+" : "-"}{vnd(Math.abs(t.amount))}</td>
                  <td className="p-1">{vnd(t.balance_after)}</td><td className="p-1">{t.note}</td>
                  <td className="p-1">{new Date(t.created_at + "Z").toLocaleString("vi-VN")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
