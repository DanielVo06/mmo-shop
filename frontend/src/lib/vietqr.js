/** Ảnh VietQR động từ img.vietqr.io: tự điền ngân hàng, số tài khoản, số tiền và nội dung chuyển khoản. */
export function buildVietQrUrl(bankCode, accountNo, amount, memo, accountName = "") {
  const q = new URLSearchParams();
  if (amount > 0) q.set("amount", String(amount));
  q.set("addInfo", memo);
  if (accountName) q.set("accountName", accountName);
  return `https://img.vietqr.io/image/${encodeURIComponent(bankCode)}-${encodeURIComponent(accountNo)}-compact2.png?${q}`;
}
