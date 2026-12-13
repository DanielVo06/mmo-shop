# MMO Shop: tiến độ và quy ước (đọc file này trước khi làm tiếp)

Web bán tài khoản/key tự động. Kế hoạch gốc 12 task (xem bộ nhớ Claude hoặc `docs/superpowers/plans/2026-12-12-mmo-shop.md` nếu có).
Stack: FastAPI + SQLAlchemy 2 + MySQL 8 (Docker) | React (Vite) + Tailwind 4 | Vitest.

## Trạng thái
Task 1 đến 11 đã xong (backend 106 test, frontend 15 test). **Còn Task 12: deploy** (VPS Ubuntu, Nginx, systemd, Certbot).

## Chạy test
- MySQL: `docker compose up -d` (thư mục gốc), chờ 30 giây.
- Backend: `cd backend`, `.\venv\Scripts\python.exe -m pytest -v` (cần MySQL đang chạy, database `mmo_test`).
- Frontend: `cd frontend`, `npm test` (PowerShell chặn script thì dùng `npm.cmd`).
- Chạy thật: backend `python -m uvicorn app.main:app --reload`, frontend `npm run dev` (Vite chuyển `/api` sang cổng 8000).

## Khác với plan gốc (đã quyết định khi làm)
- `import_stock` nằm ở `app/services/stock.py`; fixture test xóa dữ liệu sau mỗi test thay vì rollback (cần cho test đa luồng).
- Mua hàng: số lượng 1 đến 1000. Khóa luôn theo thứ tự `users` rồi `product_stocks`.
- Hoàn tiền die: hoàn đúng giá khách đã trả (`order.total / quantity`). Admin dán nội dung tài khoản die để hoàn hàng loạt (`POST /admin/stock/dead-bulk`, tối đa 500 dòng).
- Doanh thu hôm nay = tiền bán trừ tiền hoàn, tính theo giờ Việt Nam (`SHOP_UTC_OFFSET_HOURS`, mặc định 7). Mọi kết nối DB chạy giờ UTC.
- Webhook SePay: ref lưu dạng `sepay:<id>`. Nhận tiền không khớp mã nạp thì chỉ ghi log và báo Telegram, admin xử lý tay.
- Telegram báo: nạp tiền, đơn từ 1.000.000đ, kho còn từ 5 trở xuống, tiền vào không khớp mã. Chưa có token thì bỏ qua.
- Rate limit: `/auth/login` 10 lần mỗi phút theo IP, `/buy` 30 lần mỗi phút theo user (đếm trong bộ nhớ).
- Frontend thêm trang Quản trị: danh mục, sản phẩm, nhập kho, dashboard, hoàn tiền.

## Việc cần làm khi deploy (Task 12)
- Biến môi trường backend: `DATABASE_URL`, `JWT_SECRET` (chuỗi dài ngẫu nhiên), `WEBHOOK_SECRET`, `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`, `SHOP_UTC_OFFSET_HOURS`. Không đưa lên GitHub.
- Frontend build cần `frontend/.env`: `VITE_BANK_CODE`, `VITE_BANK_ACCOUNT`, `VITE_BANK_NAME`.
- Chạy uvicorn với `--proxy-headers` để rate limit thấy đúng IP khách khi đứng sau Nginx.
- Tạo admin: đăng ký tài khoản rồi `UPDATE users SET role='admin' WHERE email='...';`.
- Tạo bảng trên server bằng `backend/app/schema.sql`.

## Chuyển sang chat khác
`git archive --format=zip -o mmo-shop.zip HEAD` ở thư mục gốc, đính kèm vào chat mới kèm tin nhắn: làm tiếp Task 12 theo `docs/PROGRESS.md`.
