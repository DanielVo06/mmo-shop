# MMO Shop: tiến độ và quy ước (đọc file này trước khi làm tiếp)

Web bán tài khoản/key tự động. Kế hoạch gốc 12 task (xem bộ nhớ Claude hoặc `docs/superpowers/plans/2026-12-12-mmo-shop.md` nếu có).
Stack: FastAPI + SQLAlchemy 2 + MySQL 8 (Docker) | React (Vite) + Tailwind 4 | Vitest.

## Trạng thái
Task 1 đến 12 đã viết xong (backend 118 test, frontend 19 test). Task 12 (deploy): file cấu hình và hướng dẫn trong `deploy/`, việc chạy trên VPS do chủ dự án làm theo `deploy/README.md`.

## Mở rộng sau plan gốc
- Quản lý user (tab Quản trị > Người dùng): tìm theo email, xem lịch sử, cộng/trừ tiền tay (bắt buộc ghi lý do, có báo Telegram, không cho số dư âm), khóa/mở khóa tài khoản (user bị khóa không đăng nhập được, token cũ bị từ chối, nhưng vẫn nhận tiền nạp). Giao dịch loại `adjust` có cột `note`.
- Thống kê theo ngày (tab Thống kê, `GET /admin/stats?days=`): đơn, tiền bán, tiền hoàn, doanh thu ròng, tiền khách nạp; tính theo giờ cửa hàng.
- **Database tạo trước khi có tính năng này phải chạy `backend/migrations/001_user_admin.sql` một lần** (database mới tạo từ `schema.sql` đã có sẵn).
- Chưa làm: Casso/PayOS (hiện chỉ SePay). Đã cân nhắc, chủ dự án chọn dùng SePay trước.
- Giao diện khách (đăng nhập, cửa hàng, đơn hàng, nạp tiền) đã thiết kế lại: nền sáng, màu cobalt, font Be Vietnam Pro (gói `@fontsource/be-vietnam-pro`, cần `npm install`), chuyển động vừa phải (đếm số tồn kho, danh sách hiện lần lượt, hộp thoại mua). Màu và font khai báo trong `frontend/src/index.css`. Trang Quản trị chưa thiết kế lại, chỉ đổi cùng màu chủ đạo.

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

## Deploy
Xem `deploy/README.md` (Nginx, systemd, Certbot, SePay, Telegram, sao lưu). Backend chỉ chạy 1 worker vì rate limit đếm trong bộ nhớ.

## Chuyển sang chat khác
`git archive --format=zip -o mmo-shop.zip HEAD` ở thư mục gốc, đính kèm vào chat mới kèm tin nhắn: làm tiếp theo `docs/PROGRESS.md`.
