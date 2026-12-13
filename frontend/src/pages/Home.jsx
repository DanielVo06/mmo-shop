import { useCallback, useEffect, useState } from "react";
import { request } from "../api";
import BuyModal from "../components/BuyModal";
import ProductTable from "../components/ProductTable";

export default function Home({ refreshMe }) {
  const [categories, setCategories] = useState([]);
  const [active, setActive] = useState(null);
  const [buying, setBuying] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const cats = await request("/products");
      setCategories(cats);
      setActive((a) => a ?? cats[0]?.id ?? null);
    } catch (e) {
      setError(e.message);
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const current = categories.find((c) => c.id === active);
  return (
    <>
      {error && <p className="mb-2 text-red-600">{error}</p>}
      <nav className="mb-3 flex flex-wrap gap-2">
        {categories.map((c) => (
          <button key={c.id} onClick={() => setActive(c.id)}
            className={`rounded-full border px-4 py-1 text-sm ${c.id === active ? "bg-blue-600 text-white" : "bg-white"}`}>{c.name}</button>
        ))}
      </nav>
      {current ? <ProductTable products={current.products} onBuy={setBuying} /> : <p className="text-gray-500">Chưa có sản phẩm.</p>}
      {buying && (
        <BuyModal product={buying}
          onClose={() => { setBuying(null); load(); refreshMe(); }}
          onConfirm={(quantity) => request("/buy", { method: "POST", body: { product_id: buying.id, quantity } })} />
      )}
    </>
  );
}
