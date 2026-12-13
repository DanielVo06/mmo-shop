import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";

const request = vi.fn();
vi.mock("../api", () => ({ request: (...a) => request(...a) }));
import StockImportForm from "./StockImportForm";
import DeadAccountTool from "./DeadAccountTool";

const products = [{ id: 5, name: "Gmail cổ" }, { id: 6, name: "Facebook" }];

test("StockImportForm sends {text} to the product's stock endpoint and shows the result", async () => {
  request.mockResolvedValue({ added: 3, skipped_duplicate: 2 });
  const user = userEvent.setup();
  render(<StockImportForm products={products} />);
  await user.selectOptions(screen.getByLabelText("Sản phẩm"), "5");
  await user.click(screen.getByLabelText("Danh sách tài khoản"));
  await user.paste("u1|p1|2fa\nu2|p2|2fa");
  await user.click(screen.getByRole("button", { name: "Nhập kho" }));
  expect(request).toHaveBeenCalledWith("/admin/products/5/stock", { method: "POST", body: { text: "u1|p1|2fa\nu2|p2|2fa" } });
  expect(await screen.findByText(/Đã thêm 3/)).toHaveTextContent("bỏ qua 2");
});

test("StockImportForm disables submit until a product and text are given", () => {
  render(<StockImportForm products={products} />);
  expect(screen.getByRole("button", { name: "Nhập kho" })).toBeDisabled();
});

test("DeadAccountTool asks to confirm, posts lines and lists each result", async () => {
  request.mockResolvedValue({ results: [
    { line: "a|1", status: "refunded", refunded: 5000 },
    { line: "zzz", status: "not_found", refunded: 0 },
  ] });
  vi.spyOn(window, "confirm").mockReturnValue(true);
  const user = userEvent.setup();
  render(<DeadAccountTool />);
  await user.click(screen.getByLabelText("Tài khoản die (mỗi dòng một tài khoản)"));
  await user.paste("a|1\nzzz");
  await user.click(screen.getByRole("button", { name: "Hoàn tiền" }));
  expect(request).toHaveBeenCalledWith("/admin/stock/dead-bulk", { method: "POST", body: { text: "a|1\nzzz" } });
  expect(await screen.findByText(/Đã hoàn 5\.000đ/)).toBeInTheDocument();
  expect(screen.getByText(/Không tìm thấy/)).toBeInTheDocument();
});
