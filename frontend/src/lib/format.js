export const vnd = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".") + "đ";
