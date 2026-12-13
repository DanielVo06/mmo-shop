# Hướng dẫn deploy lên VPS Ubuntu 24.04

Chuẩn bị: VPS (Ubuntu 24.04, khoảng 1 GB RAM là đủ), một tên miền, và máy Windows của bạn đã có repo này.
Dưới đây `shop.example.com` là tên miền của bạn, `IP_VPS` là địa chỉ IP của VPS.

## 1. Trỏ tên miền
Tại nơi quản lý tên miền, tạo bản ghi **A**: `shop.example.com` trỏ về `IP_VPS`. Nếu dùng Cloudflare thì để **DNS only** (đám mây xám), vì chế độ proxy làm backend thấy sai IP khách và rate limit hoạt động sai.

## 2. Cài phần mềm trên VPS
```bash
ssh root@IP_VPS
apt update && apt upgrade -y
apt install -y nginx mysql-server python3-venv unzip certbot python3-certbot-nginx ufw
ufw allow OpenSSH && ufw allow "Nginx Full" && ufw --force enable
```

## 3. Tạo database
```bash
openssl rand -hex 16        # copy kết quả làm MAT_KHAU_MYSQL
mysql -e "CREATE DATABASE mmo_shop CHARACTER SET utf8mb4; CREATE USER 'mmo'@'localhost' IDENTIFIED BY 'MAT_KHAU_MYSQL'; GRANT ALL ON mmo_shop.* TO 'mmo'@'localhost';"
```
MySQL mặc định chỉ nhận kết nối từ chính VPS, không mở ra Internet. Giữ nguyên như vậy.

## 4. Đưa code backend lên
Trên máy Windows, ở thư mục gốc dự án (đã commit hết):
```powershell
git archive --format=zip -o mmo-shop.zip HEAD
scp mmo-shop.zip root@IP_VPS:/root/
```
Trên VPS:
```bash
useradd --system --create-home --shell /usr/sbin/nologin mmo
mkdir -p /opt/mmo-shop && unzip -o /root/mmo-shop.zip -d /opt/mmo-shop
mysql mmo_shop < /opt/mmo-shop/backend/app/schema.sql      # tạo 6 bảng (chỉ làm một lần)
cd /opt/mmo-shop/backend && python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
cp /opt/mmo-shop/deploy/backend.env.example .env
openssl rand -hex 32        # dán vào JWT_SECRET trong .env
openssl rand -hex 32        # dán vào WEBHOOK_SECRET trong .env (ghi lại để dùng ở bước 8)
nano .env                   # điền MAT_KHAU_MYSQL, JWT_SECRET, WEBHOOK_SECRET, (tùy chọn) Telegram
chown -R mmo:mmo /opt/mmo-shop && chmod 600 .env
cp /opt/mmo-shop/deploy/backend.service /etc/systemd/system/mmo-backend.service
systemctl daemon-reload && systemctl enable --now mmo-backend
systemctl status mmo-backend        # phải thấy "active (running)"
curl http://127.0.0.1:8000/health   # phải ra {"ok":true}
```

## 5. Build và đưa frontend lên
Trên máy Windows, trong `frontend`: sao chép `.env.example` thành `.env`, điền ngân hàng nhận tiền thật, rồi:
```powershell
npm run build
scp -r dist/* root@IP_VPS:/var/www/mmo-shop/
```
(Tạo thư mục trước trên VPS nếu chưa có: `mkdir -p /var/www/mmo-shop`.) Mỗi lần sửa thông tin ngân hàng phải build lại.

## 6. Cấu hình Nginx và HTTPS
```bash
cp /opt/mmo-shop/deploy/nginx.conf /etc/nginx/sites-available/mmo-shop
sed -i 's/shop.example.com/TEN_MIEN_CUA_BAN/' /etc/nginx/sites-available/mmo-shop
ln -s /etc/nginx/sites-available/mmo-shop /etc/nginx/sites-enabled/ && rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
certbot --nginx -d TEN_MIEN_CUA_BAN       # nhập email, chọn đồng ý, chọn redirect sang HTTPS
```
Certbot tự gia hạn chứng chỉ. Kiểm tra: `certbot renew --dry-run`.

## 7. Tạo tài khoản admin
Mở `https://TEN_MIEN_CUA_BAN`, đăng ký tài khoản của bạn, rồi trên VPS:
```bash
mysql mmo_shop -e "UPDATE users SET role='admin' WHERE email='email-cua-ban';"
```
Đăng xuất, đăng nhập lại, vào mục **Quản trị** để tạo danh mục, sản phẩm và nhập kho.

## 8. Nối webhook nạp tiền (SePay)
Trong trang quản lý SePay, tạo webhook: URL `https://TEN_MIEN_CUA_BAN/api/webhook/bank`, kiểu xác thực **API Key**, giá trị là `WEBHOOK_SECRET` trong `.env`. Nội dung chuyển khoản khách dùng là `NAP<id>` như trang Nạp tiền hiển thị.

## 9. Telegram (tùy chọn)
Tạo bot qua @BotFather để lấy token, thêm bot vào nhóm, lấy `chat id` từ `https://api.telegram.org/bot<TOKEN>/getUpdates`, điền vào `.env` rồi `systemctl restart mmo-backend`.

## 10. Kiểm tra cuối
```bash
curl -I https://TEN_MIEN_CUA_BAN/api/products          # 200
curl -I https://TEN_MIEN_CUA_BAN/api/docs              # 404 (tài liệu API đã ẩn)
journalctl -u mmo-backend -n 50 --no-pager             # xem log nếu có lỗi
```
Rồi thử: đăng ký tài khoản khách, nạp một khoản nhỏ thật (ví dụ 10.000đ), mua một đơn, xem số dư và đơn hàng đúng. Chưa thử đủ các bước này thì chưa cho khách thật vào.

## Cập nhật phiên bản sau này
Backend: `git archive` rồi `scp`, `unzip -o` đè lên `/opt/mmo-shop`, `chown -R mmo:mmo /opt/mmo-shop`, `systemctl restart mmo-backend` (file `.env` và `venv` không bị đụng; nếu `requirements.txt` đổi thì chạy lại `pip install -r`). Frontend: `npm run build` rồi `scp` lại `dist`. Thay đổi bảng database phải chạy SQL tay, không có công cụ migrate.

## Sao lưu
```bash
mkdir -p /root/backup && echo '0 3 * * * root mysqldump mmo_shop | gzip > /root/backup/mmo_$(date +\%F).sql.gz && find /root/backup -mtime +14 -delete' > /etc/cron.d/mmo-backup
```
Nên thỉnh thoảng tải thư mục `/root/backup` về máy của bạn, vì sao lưu cùng VPS thì VPS hỏng là mất cả hai.
