import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

const request = vi.fn().mockResolvedValue([
  { date: "2026-12-12", orders: 1, sales: 5000, refunds: 0, net: 5000, topups: 0 },
  { date: "2026-12-13", orders: 2, sales: 10000, refunds: 2000, net: 8000, topups: 100000 },
]);
vi.mock("../api", () => ({ request: (...a) => request(...a) }));
import Stats from "./Stats";

test("Stats loads 30 days by default and shows totals and one row per day", async () => {
  render(<Stats />);
  expect(await screen.findByTestId("total-net")).toHaveTextContent("13.000đ");
  expect(request).toHaveBeenCalledWith("/admin/stats?days=30");
  expect(screen.getByTestId("total-orders")).toHaveTextContent("3");
  expect(screen.getByTestId("total-topups")).toHaveTextContent("100.000đ");
  expect(screen.getAllByTestId("day-row")).toHaveLength(2);
});
