import { useState } from "react";
import { request, setToken } from "../api";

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

  return (
    <form onSubmit={submit} className="mx-auto mt-20 w-full max-w-sm space-y-3 rounded-lg border bg-white p-6 shadow">
      <h1 className="text-xl font-semibold">{mode === "login" ? "Đăng nhập" : "Đăng ký"}</h1>
      <input className="w-full rounded border p-2" type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
      <input className="w-full rounded border p-2" type="password" placeholder="Mật khẩu (tối thiểu 8 ký tự)" value={password} onChange={(e) => setPassword(e.target.value)} required />
      {error && <p className="text-sm text-red-600">{error}</p>}
      <button className="w-full rounded bg-blue-600 py-2 text-white disabled:opacity-40" disabled={busy}>{mode === "login" ? "Đăng nhập" : "Tạo tài khoản"}</button>
      <button type="button" className="w-full text-sm text-blue-600" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "Chưa có tài khoản? Đăng ký" : "Đã có tài khoản? Đăng nhập"}
      </button>
    </form>
  );
}
