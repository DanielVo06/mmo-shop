import { useEffect, useState } from "react";
import { request } from "../api";
import { vnd } from "../lib/format";
import { buildVietQrUrl } from "../lib/vietqr";

const BANK = {
  code: import.meta.env.VITE_BANK_CODE || "MB",
  account: import.meta.env.VITE_BANK_ACCOUNT || "0000000000",
  name: import.meta.env.VITE_BANK_NAME || "TEN CHU TAI KHOAN",
};
const LABELS = { topup: "Nạp tiền", purchase: "Mua hàng", refund: "Hoàn tiền", adjust: "Điều chỉnh" };

export default function Topup({ me, refreshMe }) {
  const [amount, setAmount] = useState("");
  const [history, setHistory] = useState([]);
  const memo = `NAP${me.id}`;
  const load = () => request("/me/transactions").then(setHistory).catch(() => {});

  useEffect(() => {
    load();
    const t = setInterval(() => { load(); refreshMe(); }, 10000); // tự cập nhật sau khi chuyển khoản
    return () => clearInterval(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="grid gap-6 md:grid-cols-2">
      <section className="rounded-lg border bg-white p-4">
        <h2 className="mb-2 font-semibold">Nạp tiền bằng chuyển khoản</h2>
        <input className="mb-3 w-full rounded border p-2" type="number" min="0" placeholder="Số tiền (không bắt buộc)" value={amount} onChange={(e) => setAmount(e.target.value)} />
        <img className="mx-auto w-64" alt="Mã VietQR" src={buildVietQrUrl(BANK.code, BANK.account, Number(amount) || 0, memo, BANK.name)} />
        <p className="mt-3 text-sm">Ngân hàng <b>{BANK.code}</b> · STK <b>{BANK.account}</b> · {BANK.name}</p>
        <p className="text-sm">Nội dung chuyển khoản (bắt buộc đúng): <b>{memo}</b></p>
        <p className="mt-1 text-xs text-gray-500">Tiền vào thường sau vài chục giây. Sai nội dung thì không tự cộng được.</p>
      </section>
      <section className="rounded-lg border bg-white p-4">
        <h2 className="mb-2 font-semibold">Biến động số dư</h2>
        <table className="w-full text-sm">
          <thead className="border-b text-left"><tr><th className="p-1">Loại</th><th className="p-1">Số tiền</th><th className="p-1">Số dư sau</th><th className="p-1">Thời gian</th></tr></thead>
          <tbody>
            {history.map((t) => (
              <tr key={t.id} className="border-b">
                <td className="p-1">{LABELS[t.type] ?? t.type}{t.note ? ` (${t.note})` : ""}</td>
                <td className={`p-1 ${t.amount < 0 ? "text-red-600" : "text-green-700"}`}>{t.amount > 0 ? "+" : "-"}{vnd(Math.abs(t.amount))}</td>
                <td className="p-1">{vnd(t.balance_after)}</td>
                <td className="p-1">{new Date(t.created_at + "Z").toLocaleString("vi-VN")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
