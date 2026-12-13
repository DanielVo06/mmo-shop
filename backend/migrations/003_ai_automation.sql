CREATE TABLE IF NOT EXISTS ai_agent_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  agent_name VARCHAR(64) NOT NULL,
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  finished_at DATETIME NULL,
  scanned_count INT NOT NULL DEFAULT 0,
  summary VARCHAR(500) NOT NULL DEFAULT '',
  details_json JSON NULL,
  status ENUM('running','success','failed') NOT NULL,
  error_text VARCHAR(1000) NULL,
  INDEX idx_ai_log_agent_started (agent_name, started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT IGNORE INTO agent_config (agent_name, enabled, auto_apply) VALUES
  ('product_agent', 1, 0),
  ('user_scanner_agent', 1, 0),
  ('assistant_agent', 1, 0);

CREATE TABLE IF NOT EXISTS ai_alerts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  agent_name VARCHAR(64) NOT NULL,
  alert_type VARCHAR(64) NOT NULL,
  severity ENUM('low','medium','high','info') NOT NULL DEFAULT 'info',
  subject_type VARCHAR(64) NOT NULL,
  subject_id INT NULL,
  title VARCHAR(200) NOT NULL,
  message VARCHAR(1000) NOT NULL,
  payload_json JSON NULL,
  status ENUM('open','reviewed','dismissed') NOT NULL DEFAULT 'open',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_ai_alert_agent_status (agent_name, status),
  INDEX idx_ai_alert_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
