import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import ProductTable from "./ProductTable";

const products = [
  { id: 1, name: "Gmail cổ", description: "mô tả ngắn", price: 5000, in_stock: 3, sold: 9 },
  { id: 2, name: "Hết hàng", description: "", price: 7000, in_stock: 0, sold: 4 },
];

test("ProductTable shows columns and disables buy when out of stock", async () => {
  const onBuy = vi.fn();
  render(<ProductTable products={products} onBuy={onBuy} />);
  for (const h of ["Tên", "Mô tả", "Tồn kho", "Đã bán", "Giá"]) expect(screen.getByText(h)).toBeInTheDocument();
  expect(screen.getByText("5.000đ")).toBeInTheDocument();
  const buttons = screen.getAllByRole("button", { name: "Mua" });
  expect(buttons[1]).toBeDisabled();
  await userEvent.click(buttons[0]);
  expect(onBuy).toHaveBeenCalledWith(products[0]);
});
