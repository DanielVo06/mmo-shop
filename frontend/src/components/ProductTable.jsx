import Icon from "./Icon";
import { vnd } from "../lib/format";

const LOW_STOCK = 5;
const COLS = "md:grid-cols-[minmax(0,2fr)_minmax(0,1.6fr)_6.5rem_6rem_7rem_6rem]";

function StockChip({ n }) {
  if (n < 1) return <span className="rounded-full bg-fog px-2.5 py-1 text-xs font-medium text-mute">Hết hàng</span>;
  const low = n <= LOW_STOCK;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${low ? "bg-sun-50 text-sun" : "bg-leaf-50 text-leaf"}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${low ? "bg-sun" : "bg-leaf"}`} />
      Còn {n}
    </span>
  );
}

export default function ProductTable({ products, onBuy }) {
  return (
    <div role="table" aria-label="Danh sách sản phẩm" className="space-y-2">
      <div role="row" className={`hidden gap-4 px-5 text-xs font-medium text-mute md:grid ${COLS}`}>
        {["Tên", "Mô tả", "Tồn kho", "Đã bán", "Giá"].map((h) => <div role="columnheader" key={h}>{h}</div>)}
        <div />
      </div>
      {products.map((p, i) => (
        <div key={p.id} role="row" style={{ "--i": Math.min(i, 10) }}
          className={`enter grid grid-cols-2 items-center gap-x-4 gap-y-2 rounded-xl border border-line bg-white px-4 py-3 transition duration-200 hover:-translate-y-0.5 hover:border-cobalt/40 hover:shadow-md md:px-5 ${COLS}`}>
          <div role="cell" className="order-1 font-semibold md:order-none">{p.name}</div>
          <div role="cell" className="order-3 col-span-2 line-clamp-2 text-sm text-mute md:order-none md:col-span-1">{p.description}</div>
          <div role="cell" className="order-4 md:order-none"><StockChip n={p.in_stock} /></div>
          <div role="cell" className="tabular order-5 text-right text-sm text-mute md:order-none md:text-left">{p.sold} đã bán</div>
          <div role="cell" className="tabular order-2 text-right text-lg font-bold text-cobalt md:order-none md:text-left">{vnd(p.price)}</div>
          <div role="cell" className="order-6 col-span-2 md:order-none md:col-span-1">
            <button disabled={p.in_stock < 1} onClick={() => onBuy(p)}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-cobalt px-4 py-2 text-sm font-semibold text-white transition hover:bg-cobalt-700 active:scale-95 disabled:bg-line disabled:text-mute disabled:active:scale-100">
              <Icon name="bolt" />Mua
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
