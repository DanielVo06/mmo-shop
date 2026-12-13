import { useState } from "react";
import { request, setToken } from "../api";
import Icon from "../components/Icon";

const PERKS = [
  ["bolt", "Nhận tài khoản ngay sau khi mua"],
  ["wallet", "Nạp tiền bằng chuyển khoản, số dư tự động cập nhật"],
  ["receipt", "Xem lại và tải đơn hàng bất cứ lúc nào"],
];

export default function Login({ onLoggedIn }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "register") await request("/auth/register", { method: "POST", body: { email, password } });
      const { access_token } = await request("/auth/login", { method: "POST", body: { email, password } });
      setToken(access_token);
      onLoggedIn();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const field = "w-full rounded-xl border border-line bg-white px-3.5 py-3 outline-none transition focus:border-cobalt focus:ring-4 focus:ring-cobalt/10";
  return (
    <main className="mx-auto grid min-h-screen max-w-5xl items-center gap-8 p-5 md:grid-cols-2">
      <section className="enter" style={{ "--i": 0 }}>
        <div className="flex items-center gap-2.5">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-cobalt text-white"><Icon name="bolt" className="h-5 w-5" /></span>
          <span className="text-xl font-bold">MMO Shop</span>
        </div>
        <h1 className="mt-8 text-4xl font-bold leading-tight tracking-tight md:text-5xl">Mua tài khoản, nhận ngay trong vài giây.</h1>
        <ul className="mt-8 space-y-4">
          {PERKS.map(([icon, text], i) => (
            <li key={text} className="enter flex items-center gap-3" style={{ "--i": i + 2 }}>
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-cobalt-50 text-cobalt"><Icon name={icon} className="h-[18px] w-[18px]" /></span>
              <span className="text-mute">{text}</span>
            </li>
          ))}
        </ul>
      </section>
      <form onSubmit={submit} className="enter space-y-4 rounded-2xl border border-line bg-white p-7 shadow-sm" style={{ "--i": 3 }}>
        <h2 className="text-xl font-bold">{mode === "login" ? "Đăng nhập" : "Tạo tài khoản"}</h2>
        <div>
          <label htmlFor="email" className="mb-1 block text-sm font-medium">Email</label>
          <input id="email" className={field} type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </div>
        <div>
          <label htmlFor="password" className="mb-1 block text-sm font-medium">Mật khẩu</label>
          <input id="password" className={field} type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} placeholder="Tối thiểu 8 ký tự" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </div>
        {error && <p role="alert" className="rounded-lg bg-rose/10 px-3 py-2 text-sm text-rose">{error}</p>}
        <button className="w-full rounded-xl bg-cobalt py-3 font-semibold text-white transition hover:bg-cobalt-700 active:scale-[.98] disabled:opacity-50" disabled={busy}>
          {busy ? "Đang xử lý…" : mode === "login" ? "Đăng nhập" : "Tạo tài khoản"}
        </button>
        <button type="button" className="w-full text-sm font-medium text-cobalt hover:underline" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
          {mode === "login" ? "Chưa có tài khoản? Đăng ký" : "Đã có tài khoản? Đăng nhập"}
        </button>
      </form>
    </main>
  );
}
