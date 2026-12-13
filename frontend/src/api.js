const BASE = "/api";

export const getToken = () => localStorage.getItem("token");
export const setToken = (t) => (t ? localStorage.setItem("token", t) : localStorage.removeItem("token"));

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

/** Gọi backend, tự gắn JWT. Lỗi trả về ApiError có `status` và `message` tiếng Việt. */
export async function request(path, { method = "GET", body } = {}) {
  const token = getToken();
  const res = await fetch(BASE + path, {
    method,
    headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) {
      setToken(null); // phiên hết hạn
      window.dispatchEvent(new Event("auth:expired"));
    }
    const detail = data?.detail;
    const message = res.status === 429 ? "Bạn thao tác quá nhanh, thử lại sau ít phút" : typeof detail === "string" ? detail : "Dữ liệu không hợp lệ";
    throw new ApiError(res.status, message);
  }
  return data;
}
