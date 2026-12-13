import { vi } from "vitest";
import { downloadTxt, joinAccounts } from "./exportAccounts";

test("joinAccounts joins one account per line", () => {
  expect(joinAccounts(["a|1", "b|2"])).toBe("a|1\nb|2");
  expect(joinAccounts([])).toBe("");
});

test("downloadTxt saves a .txt file with the given name", () => {
  URL.createObjectURL = vi.fn(() => "blob:x");
  URL.revokeObjectURL = vi.fn();
  let clicked;
  const spy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function () { clicked = this; });
  downloadTxt("don-7.txt", "a|1\nb|2");
  expect(clicked.download).toBe("don-7.txt");
  const blob = URL.createObjectURL.mock.calls[0][0];
  expect(blob.type).toContain("text/plain");
  expect(blob.size).toBe("a|1\nb|2".length);
  spy.mockRestore();
});
