import { useCallback, useEffect, useState } from "react";
import { request } from "../api";
import CatalogForm from "../components/CatalogForm";
import Dashboard from "../components/Dashboard";
import DeadAccountTool from "../components/DeadAccountTool";
import Stats from "../components/Stats";
import StockImportForm from "../components/StockImportForm";
import UserManager from "../components/UserManager";

const TABS = [["overview", "Tổng quan"], ["users", "Người dùng"], ["stats", "Thống kê"]];

export default function Admin() {
  const [tab, setTab] = useState("overview");
  const [products, setProducts] = useState([]);
  const [key, setKey] = useState(0);
  const load = useCallback(() => request("/products").then((cats) => setProducts(cats.flatMap((c) => c.products))).catch(() => {}), []);
  useEffect(() => { load(); }, [load, key]);
  const changed = () => setKey((k) => k + 1);

  return (
    <div className="space-y-4">
      <nav className="flex gap-2">
        {TABS.map(([id, label]) => <button key={id} onClick={() => setTab(id)} className={`rounded-full border px-4 py-1 text-sm ${tab === id ? "bg-blue-600 text-white" : "bg-white"}`}>{label}</button>)}
      </nav>
      {tab === "overview" && (<>
        <Dashboard refreshKey={key} />
        <CatalogForm onDone={changed} />
        <StockImportForm products={products} onDone={changed} />
        <DeadAccountTool onDone={changed} />
      </>)}
      {tab === "users" && <UserManager />}
      {tab === "stats" && <Stats />}
    </div>
  );
}
