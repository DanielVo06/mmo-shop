import { useCallback, useEffect, useState } from "react";
import { request } from "../api";
import CatalogForm from "../components/CatalogForm";
import Dashboard from "../components/Dashboard";
import DeadAccountTool from "../components/DeadAccountTool";
import StockImportForm from "../components/StockImportForm";

export default function Admin() {
  const [products, setProducts] = useState([]);
  const [key, setKey] = useState(0);
  const load = useCallback(() => request("/products").then((cats) => setProducts(cats.flatMap((c) => c.products))).catch(() => {}), []);
  useEffect(() => { load(); }, [load, key]);
  const changed = () => setKey((k) => k + 1);

  return (
    <div className="space-y-4">
      <Dashboard refreshKey={key} />
      <CatalogForm onDone={changed} />
      <StockImportForm products={products} onDone={changed} />
      <DeadAccountTool onDone={changed} />
    </div>
  );
}
