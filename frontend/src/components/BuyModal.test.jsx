import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import BuyModal from "./BuyModal";

const product = { id: 1, name: "Gmail cổ", price: 5000, in_stock: 10 };
const setup = (onConfirm = vi.fn()) => {
  render(<BuyModal product={product} onClose={() => {}} onConfirm={onConfirm} />);
  return { onConfirm, qty: screen.getByLabelText("Số lượng"), confirm: screen.getByRole("button", { name: "Xác nhận mua" }) };
};

test("BuyModal shows total = price * quantity", async () => {
  const { qty } = setup();
  expect(screen.getByTestId("total")).toHaveTextContent("5.000đ"); // mặc định 1
  await userEvent.clear(qty);
  await userEvent.type(qty, "3");
  expect(screen.getByTestId("total")).toHaveTextContent("15.000đ");
});

test.each(["0", "-5", "11", ""])("BuyModal disables confirm when quantity is %j", async (value) => {
  const { qty, confirm } = setup();
  await userEvent.clear(qty);
  if (value) await userEvent.type(qty, value);
  expect(confirm).toBeDisabled();
});

test("BuyModal confirm sends a number", async () => {
  const { qty, confirm, onConfirm } = setup(vi.fn().mockResolvedValue({ order_id: 7, accounts: ["a|1", "b|2"] }));
  await userEvent.clear(qty);
  await userEvent.type(qty, "2");
  await userEvent.click(confirm);
  expect(onConfirm).toHaveBeenCalledWith(2);
  expect(await screen.findByText(/a\|1/)).toBeInTheDocument();
});
