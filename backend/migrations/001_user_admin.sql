-- Chạy MỘT LẦN trên database đã tạo trước đây (database mới tạo từ schema.sql đã có sẵn các thay đổi này).
ALTER TABLE users ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1;
ALTER TABLE transactions MODIFY type ENUM('topup','purchase','refund','adjust') NOT NULL;
ALTER TABLE transactions ADD COLUMN note VARCHAR(255) NULL;
