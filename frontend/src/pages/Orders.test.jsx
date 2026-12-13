import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";

vi.mock("../api", () => ({
  request: vi.fn().mockResolvedValue([
    { id: 7, product_name: "Gmail cổ", quantity: 2, total: 10000, created_at: "2026-12-13T01:00:00", accounts: ["a|1", "b|2"] },
  ]),
}));
import Orders from "./Orders";

test("Orders lists accounts, copies all and offers .txt download", async () => {
  const user = userEvent.setup();
  const write = vi.spyOn(navigator.clipboard, "writeText");
  render(<Orders />);
  expect(await screen.findByText(/Gmail cổ/)).toBeInTheDocument();
  expect(screen.getByText(/a\|1/)).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Copy tất cả" }));
  expect(write).toHaveBeenCalledWith("a|1\nb|2");
  expect(screen.getByRole("button", { name: "Tải xuống .txt" })).toBeInTheDocument();
});
