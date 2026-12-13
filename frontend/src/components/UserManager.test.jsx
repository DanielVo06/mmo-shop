import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";

const request = vi.fn();
vi.mock("../api", () => ({ request: (...a) => request(...a) }));
import UserManager from "./UserManager";

const user = { id: 3, email: "an@x.com", balance: 10000, role: "user", is_active: true, created_at: "2026-12-13T01:00:00" };
beforeEach(() => {
  request.mockReset();
  request.mockImplementation(async (path) => {
    if (path.startsWith("/admin/users?")) return [user];
    if (path === "/admin/users/3") return { user, transactions: [{ id: 1, type: "adjust", amount: 5000, balance_after: 10000, note: "bù tiền", created_at: "2026-12-13T01:00:00" }] };
    if (path === "/admin/users/3/adjust") return { balance: 60000 };
    return {};
  });
});

test("UserManager lists users, opens detail with history and adjusts balance", async () => {
  const u = userEvent.setup();
  vi.spyOn(window, "confirm").mockReturnValue(true);
  render(<UserManager />);
  await u.click(await screen.findByRole("button", { name: "Chi tiết" }));
  expect(await screen.findByText(/bù tiền/)).toBeInTheDocument();
  await u.type(screen.getByLabelText("Số tiền (âm để trừ)"), "50000");
  await u.type(screen.getByLabelText("Lý do"), "sai nội dung");
  await u.click(screen.getByRole("button", { name: "Điều chỉnh" }));
  expect(request).toHaveBeenCalledWith("/admin/users/3/adjust", { method: "POST", body: { amount: 50000, note: "sai nội dung" } });
});

test("UserManager adjust button stays disabled without amount and reason", async () => {
  const u = userEvent.setup();
  render(<UserManager />);
  await u.click(await screen.findByRole("button", { name: "Chi tiết" }));
  expect(await screen.findByRole("button", { name: "Điều chỉnh" })).toBeDisabled();
});

test("UserManager can lock a user after confirmation", async () => {
  const u = userEvent.setup();
  vi.spyOn(window, "confirm").mockReturnValue(true);
  render(<UserManager />);
  await u.click(await screen.findByRole("button", { name: "Chi tiết" }));
  await u.click(await screen.findByRole("button", { name: "Khóa tài khoản" }));
  expect(request).toHaveBeenCalledWith("/admin/users/3/active", { method: "POST", body: { active: false } });
});
