import { useCallback, useEffect, useState } from "react";
import { getToken, request, setToken } from "./api";
import Icon from "./components/Icon";
import { vnd } from "./lib/format";
import Admin from "./pages/Admin";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Orders from "./pages/Orders";
import Topup from "./pages/Topup";

const PAGES = [["home", "Cửa hàng"], ["orders", "Đơn hàng"], ["topup", "Nạp tiền"]];
const ADMIN_PAGE = ["admin", "Quản trị"];

function Shell({ onLogout }) {
  const [page, setPage] = useState("home");
  const [me, setMe] = useState(null);
  const refreshMe = useCallback(() => request("/auth/me").then(setMe).catch(() => {}), []);
  useEffect(() => { refreshMe(); }, [refreshMe]);
  const logout = () => { setToken(null); onLogout(); };
  const pages = me?.role === "admin" ? [...PAGES, ADMIN_PAGE] : PAGES;

  return (
    <>
      <header className="sticky top-0 z-10 border-b border-line bg-white/85 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
          <button onClick={() => setPage("home")} className="flex items-center gap-2 font-bold">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-cobalt text-white"><Icon name="bolt" /></span>MMO Shop
          </button>
          <nav aria-label="Điều hướng" className="order-3 -mx-1 flex w-full gap-1 overflow-x-auto rounded-full bg-fog p-1 md:order-none md:mx-0 md:w-auto">
            {pages.map(([id, label]) => (
              <button key={id} onClick={() => setPage(id)} aria-current={page === id ? "page" : undefined}
                className={`whitespace-nowrap rounded-full px-4 py-1.5 text-sm font-medium transition ${page === id ? "bg-white text-ink shadow-sm" : "text-mute hover:text-ink"}`}>{label}</button>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            {me && (
              <button onClick={() => setPage("topup")} title="Nạp thêm tiền"
                className="tabular flex items-center gap-2 rounded-full border border-line bg-white py-1.5 pl-3 pr-1.5 text-sm font-semibold transition hover:border-cobalt">
                <Icon name="wallet" className="h-4 w-4 text-cobalt" />{vnd(me.balance)}
                <span className="grid h-6 w-6 place-items-center rounded-full bg-cobalt text-white"><Icon name="plus" className="h-3.5 w-3.5" /></span>
              </button>
            )}
            <span className="hidden max-w-40 truncate text-sm text-mute lg:block">{me?.email}</span>
            <button onClick={logout} aria-label="Đăng xuất" title="Đăng xuất" className="rounded-lg p-2 text-mute transition hover:bg-fog hover:text-ink"><Icon name="logout" className="h-5 w-5" /></button>
          </div>
        </div>
      </header>
      <main key={page} className="mx-auto max-w-6xl px-4 py-6">
        {page === "home" && <Home refreshMe={refreshMe} />}
        {page === "orders" && <Orders onGoHome={() => setPage("home")} />}
        {page === "topup" && me && <Topup me={me} refreshMe={refreshMe} />}
        {page === "admin" && me?.role === "admin" && <Admin />}
      </main>
    </>
  );
}

export default function App() {
  const [loggedIn, setLoggedIn] = useState(!!getToken());
  useEffect(() => {
    const expired = () => setLoggedIn(false);
    window.addEventListener("auth:expired", expired);
    return () => window.removeEventListener("auth:expired", expired);
  }, []);
  return <div className="min-h-screen">{loggedIn ? <Shell onLogout={() => setLoggedIn(false)} /> : <Login onLoggedIn={() => setLoggedIn(true)} />}</div>;
}
