import { buildVietQrUrl } from "./vietqr";

test("buildVietQrUrl embeds bank, account, amount and encoded memo", () => {
  const url = new URL(buildVietQrUrl("MB", "0123456789", 50000, "NAP1024", "NGUYEN VAN A"));
  expect(url.pathname).toBe("/image/MB-0123456789-compact2.png");
  expect(url.searchParams.get("amount")).toBe("50000");
  expect(url.searchParams.get("addInfo")).toBe("NAP1024");
  expect(url.searchParams.get("accountName")).toBe("NGUYEN VAN A");
});

test("buildVietQrUrl encodes special characters and omits empty amount", () => {
  const raw = buildVietQrUrl("MB", "1", 0, "NAP1 &x=y", "A B");
  expect(raw).not.toContain(" ");
  expect(raw).not.toContain("&x=y");
  expect(new URL(raw).searchParams.get("addInfo")).toBe("NAP1 &x=y");
  expect(new URL(raw).searchParams.has("amount")).toBe(false);
});
