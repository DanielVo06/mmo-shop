import { useCallback, useEffect, useState } from "react";
import { request } from "../api";
import BuyModal from "../components/BuyModal";
import Icon from "../components/Icon";
import ProductTable from "../components/ProductTable";

const fold = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d");

function CountUp({ value }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) { setN(value); return; }
    let raf;
    const t0 = performance.now();
    const tick = (t) => {
      const k = Math.min(1, (t - t0) / 900);
      setN(Math.round(value * (1 - Math.pow(1 - k, 3))));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);
  return <span className="tabular">{n.toLocaleString("vi-VN")}</span>;
}

function Skeleton() {
  return <div className="space-y-2">{[0, 1, 2, 3].map((i) => <div key={i} className="h-16 animate-pulse rounded-xl border border-line bg-white" />)}</div>;
}

export default function Home({ refreshMe }) {
  const [categories, setCategories] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const [active, setActive] = useState(null);
  const [q, setQ] = useState("");
  const [buying, setBuying] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const cats = await request("/products");
      setCategories(cats);
      setActive((a) => a ?? cats[0]?.id ?? null);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoaded(true);
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const all = categories.flatMap((c) => c.products);
  const totalStock = all.reduce((a, p) => a + p.in_stock, 0);
  const query = fold(q.trim());
  const shown = query ? all.filter((p) => fold(p.name).includes(query)) : categories.find((c) => c.id === active)?.products ?? [];

  return (
    <>
      <section className="enter mb-6 flex flex-wrap items-end justify-between gap-4" style={{ "--i": 0 }}>
        <div>
          <p className="flex items-center gap-2 text-sm font-medium text-leaf">
            <span className="pulse-dot h-2 w-2 rounded-full bg-leaf" />Sẵn sàng giao ngay
          </p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight md:text-5xl">
            {loaded ? <CountUp value={totalStock} /> : "…"} <span className="font-semibold text-mute">tài khoản trong kho</span>
          </h1>
        </div>
        <label className="relative block w-full sm:w-72">
          <span className="sr-only">Tìm sản phẩm</span>
          <Icon name="search" className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mute" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Tìm sản phẩm"
            className="w-full rounded-xl border border-line bg-white py-2.5 pl-9 pr-3 text-sm outline-none transition focus:border-cobalt focus:ring-4 focus:ring-cobalt/10" />
        </label>
      </section>

      {error && <p role="alert" className="mb-3 rounded-lg bg-rose/10 px-3 py-2 text-sm text-rose">{error}</p>}

      {!query && categories.length > 0 && (
        <nav className="enter mb-4 flex flex-wrap gap-2" style={{ "--i": 1 }} aria-label="Danh mục">
          {categories.map((c) => (
            <button key={c.id} onClick={() => setActive(c.id)}
              className={`rounded-full border px-4 py-1.5 text-sm font-medium transition ${c.id === active ? "border-ink bg-ink text-white" : "border-line bg-white text-mute hover:border-ink hover:text-ink"}`}>
              {c.name}<span className="ml-1.5 text-xs opacity-60">{c.products.length}</span>
            </button>
          ))}
        </nav>
      )}

      {!loaded ? <Skeleton /> : shown.length > 0 ? (
        <ProductTable key={query ? "search" : active} products={shown} onBuy={setBuying} />
      ) : (
        <p className="rounded-xl border border-dashed border-line bg-white p-8 text-center text-mute">
          {query ? "Không có sản phẩm nào khớp từ khóa. Thử một từ ngắn hơn." : "Chưa có sản phẩm nào. Bạn quay lại sau nhé."}
        </p>
      )}

      {buying && (
        <BuyModal product={buying}
          onClose={() => { setBuying(null); load(); refreshMe(); }}
          onConfirm={(quantity) => request("/buy", { method: "POST", body: { product_id: buying.id, quantity } })} />
      )}
    </>
  );
}
