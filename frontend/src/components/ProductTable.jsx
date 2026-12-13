import { vnd } from "../lib/format";

export default function ProductTable({ products, onBuy }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b bg-gray-50">
          <tr>{["Tên", "Mô tả", "Tồn kho", "Đã bán", "Giá", ""].map((h) => <th key={h} className="p-2">{h}</th>)}</tr>
        </thead>
        <tbody>
          {products.map((p) => (
            <tr key={p.id} className="border-b">
              <td className="p-2 font-medium">{p.name}</td>
              <td className="p-2 text-gray-600">{p.description}</td>
              <td className="p-2">{p.in_stock}</td>
              <td className="p-2">{p.sold}</td>
              <td className="p-2">{vnd(p.price)}</td>
              <td className="p-2">
                <button className="rounded bg-blue-600 px-3 py-1 text-white disabled:opacity-40" disabled={p.in_stock < 1} onClick={() => onBuy(p)}>Mua</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
