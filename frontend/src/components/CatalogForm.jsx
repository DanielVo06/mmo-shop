import { useEffect, useState } from "react";
import { request } from "../api";

export default function CatalogForm({ onDone }) {
  const [categories, setCategories] = useState([]);
  const [catName, setCatName] = useState("");
  const [p, setP] = useState({ category_id: "", name: "", description: "", price: "" });
  const [msg, setMsg] = useState("");
  const load = () => request("/admin/categories").then(setCategories).catch(() => {});
  useEffect(() => { load(); }, []);

  async function run(fn) {
    setMsg("");
    try { await fn(); await load(); onDone?.(); setMsg("Đã lưu"); } catch (e) { setMsg(e.message); }
  }
  const addCategory = (e) => { e.preventDefault(); run(async () => { await request("/admin/categories", { method: "POST", body: { name: catName } }); setCatName(""); }); };
  const addProduct = (e) => {
    e.preventDefault();
    run(async () => {
      await request("/admin/products", { method: "POST", body: { ...p, category_id: Number(p.category_id), price: Number(p.price) } });
      setP({ ...p, name: "", description: "", price: "" });
    });
  };

  return (
    <div className="space-y-3 rounded-lg border bg-white p-4">
      <h2 className="font-semibold">Danh mục và sản phẩm</h2>
      <form onSubmit={addCategory} className="flex gap-2">
        <input className="flex-1 rounded border p-2" placeholder="Tên danh mục mới" value={catName} onChange={(e) => setCatName(e.target.value)} />
        <button className="rounded bg-blue-600 px-3 text-white disabled:opacity-40" disabled={!catName.trim()}>Thêm</button>
      </form>
      <form onSubmit={addProduct} className="grid gap-2 md:grid-cols-2">
        <select className="rounded border p-2" value={p.category_id} onChange={(e) => setP({ ...p, category_id: e.target.value })}>
          <option value="">-- danh mục --</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <input className="rounded border p-2" placeholder="Tên sản phẩm" value={p.name} onChange={(e) => setP({ ...p, name: e.target.value })} />
        <input className="rounded border p-2" placeholder="Mô tả ngắn" value={p.description} onChange={(e) => setP({ ...p, description: e.target.value })} />
        <input className="rounded border p-2" type="number" min="1" placeholder="Giá (VNĐ)" value={p.price} onChange={(e) => setP({ ...p, price: e.target.value })} />
        <button className="rounded bg-blue-600 px-3 py-2 text-white disabled:opacity-40 md:col-span-2" disabled={!p.category_id || !p.name.trim() || !(Number(p.price) > 0)}>Thêm sản phẩm</button>
      </form>
      {msg && <p className="text-sm">{msg}</p>}
    </div>
  );
}
