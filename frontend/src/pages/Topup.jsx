import { useEffect, useState } from "react";
import { request } from "../api";
import CopyButton from "../components/CopyButton";
import { vnd } from "../lib/format";
import { buildVietQrUrl } from "../lib/vietqr";

const BANK = {
  code: import.meta.env.VITE_BANK_CODE || "MB",
  account: import.meta.env.VITE_BANK_ACCOUNT || "0000000000",
  name: import.meta.env.VITE_BANK_NAME || "TEN CHU TAI KHOAN",
};
const LABELS = { topup: "Nạp tiền", purchase: "Mua hàng", refund: "Hoàn tiền", adjust: "Điều chỉnh" };
const CHIPS = [50000, 100000, 200000, 500000];

function Row({ label, value, copy, strong }) {
  return (
    <div className="flex items-center justify-between gap-3 py-2.5">
      <div className="min-w-0">
        <div className="text-xs text-mute">{label}</div>
        <div className={`tabular break-all ${strong ? "text-lg font-bold text-cobalt" : "font-medium"}`}>{value}</div>
      </div>
      {copy && <CopyButton text={copy} label="Copy" />}
    </div>
  );
}

export default function Topup({ me, refreshMe }) {
  const [amount, setAmount] = useState("");
  const [history, setHistory] = useState([]);
  const [qrFailed, setQrFailed] = useState(false);
  const memo = `NAP${me.id}`;
  const load = () => request("/me/transactions").then(setHistory).catch(() => {});

  useEffect(() => {
    load();
    const t = setInterval(() => { load(); refreshMe(); }, 10000); // tự cập nhật sau khi chuyển khoản
    return () => clearInterval(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="grid gap-5 md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <section className="enter rounded-2xl border border-line bg-white p-5" style={{ "--i": 0 }}>
        <h2 className="text-lg font-bold">Nạp tiền bằng chuyển khoản</h2>
        <p className="mt-0.5 text-sm text-mute">Quét mã, chuyển đúng nội dung, số dư tự cộng sau vài chục giây.</p>
        <label htmlFor="amount" className="mt-4 block text-sm font-medium">Số tiền muốn nạp</label>
        <input id="amount" type="number" min="0" placeholder="Không bắt buộc" value={amount} onChange={(e) => setAmount(e.target.value)}
          className="tabular mt-1 w-full rounded-xl border border-line px-3.5 py-2.5 outline-none transition focus:border-cobalt focus:ring-4 focus:ring-cobalt/10" />
        <div className="mt-2 flex flex-wrap gap-2">
          {CHIPS.map((c) => (
            <button key={c} type="button" onClick={() => setAmount(String(c))}
              className={`tabular rounded-full border px-3 py-1 text-xs font-medium transition ${Number(amount) === c ? "border-cobalt bg-cobalt-50 text-cobalt" : "border-line text-mute hover:border-cobalt"}`}>{vnd(c)}</button>
          ))}
        </div>
        {qrFailed ? (
          <p className="mt-5 rounded-xl border border-dashed border-line p-4 text-center text-sm text-mute">Không tải được mã QR. Bạn chuyển khoản theo thông tin bên dưới là được.</p>
        ) : (
          <img className="mx-auto mt-5 w-60 rounded-xl border border-line p-2" alt="Mã VietQR" onError={() => setQrFailed(true)} src={buildVietQrUrl(BANK.code, BANK.account, Number(amount) || 0, memo, BANK.name)} />
        )}
        <div className="mt-4 divide-y divide-line">
          <Row label="Ngân hàng" value={BANK.code} />
          <Row label="Số tài khoản" value={BANK.account} copy={BANK.account} />
          <Row label="Chủ tài khoản" value={BANK.name} />
          <Row label="Nội dung chuyển khoản (bắt buộc đúng)" value={memo} copy={memo} strong />
        </div>
        <p className="mt-3 flex items-center gap-2 text-xs text-mute">
          <span className="pulse-dot h-2 w-2 shrink-0 rounded-full bg-leaf" />Đang chờ tiền vào. Sai nội dung thì hệ thống không tự cộng được.
        </p>
      </section>
      <section className="enter rounded-2xl border border-line bg-white p-5" style={{ "--i": 1 }}>
        <h2 className="text-lg font-bold">Biến động số dư</h2>
        {history.length === 0 ? <p className="mt-4 text-sm text-mute">Chưa có giao dịch nào.</p> : (
          <ul className="mt-3 divide-y divide-line">
            {history.map((t) => (
              <li key={t.id} className="flex items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <div className="font-medium">{LABELS[t.type] ?? t.type}{t.note ? <span className="font-normal text-mute"> ({t.note})</span> : null}</div>
                  <div className="text-xs text-mute">{new Date(t.created_at + "Z").toLocaleString("vi-VN")}</div>
                </div>
                <div className="text-right">
                  <div className={`tabular font-semibold ${t.amount < 0 ? "text-rose" : "text-leaf"}`}>{t.amount > 0 ? "+" : "-"}{vnd(Math.abs(t.amount))}</div>
                  <div className="tabular text-xs text-mute">Dư {vnd(t.balance_after)}</div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
