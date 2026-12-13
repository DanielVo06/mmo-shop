import { useCallback, useEffect, useState } from "react";
import { getToken, request, setToken } from "./api";
import { vnd } from "./lib/format";
import Admin from "./pages/Admin";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Orders from "./pages/Orders";
import Topup from "./pages/Topup";

const PAGES = [["home", "Trang chủ"], ["orders", "Đơn hàng"], ["topup", "Nạp tiền"]];
const ADMIN_PAGE = ["admin", "Quản trị"];

function Shell({ onLogout }) {
  const [page, setPage] = useState("home");
  const [me, setMe] = useState(null);
  const refreshMe = useCallback(() => request("/auth/me").then(setMe).catch(() => {}), []);
  useEffect(() => { refreshMe(); }, [refreshMe]);
  const logout = () => { setToken(null); onLogout(); };

  return (
    <div className="mx-auto max-w-5xl p-4">
      <header className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-xl font-semibold">MMO Shop</h1>
        <div className="flex items-center gap-3 text-sm">
          {me && <span>{me.email} · Số dư <b>{vnd(me.balance)}</b></span>}
          <button className="rounded border px-3 py-1" onClick={logout}>Đăng xuất</button>
        </div>
      </header>
      <nav className="mb-4 flex gap-4 border-b">
        {(me?.role === "admin" ? [...PAGES, ADMIN_PAGE] : PAGES).map(([id, label]) => (
          <button key={id} onClick={() => setPage(id)} className={`pb-2 ${page === id ? "border-b-2 border-blue-600 font-semibold" : "text-gray-600"}`}>{label}</button>
        ))}
      </nav>
      {page === "home" && <Home refreshMe={refreshMe} />}
      {page === "orders" && <Orders />}
      {page === "topup" && me && <Topup me={me} refreshMe={refreshMe} />}
      {page === "admin" && me?.role === "admin" && <Admin />}
    </div>
  );
}

export default function App() {
  const [loggedIn, setLoggedIn] = useState(!!getToken());
  useEffect(() => {
    const expired = () => setLoggedIn(false);
    window.addEventListener("auth:expired", expired);
    return () => window.removeEventListener("auth:expired", expired);
  }, []);
  return (
    <div className="min-h-screen bg-gray-100 text-gray-900">
      {loggedIn ? <Shell onLogout={() => setLoggedIn(false)} /> : <Login onLoggedIn={() => setLoggedIn(true)} />}
    </div>
  );
}
