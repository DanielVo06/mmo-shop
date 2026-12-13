CREATE TABLE IF NOT EXISTS agent_runs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  agent_name VARCHAR(64) NOT NULL,
  status ENUM('running','success','failed','paused') NOT NULL,
  trigger_name VARCHAR(32) NOT NULL DEFAULT 'manual',
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  finished_at DATETIME NULL,
  records_processed INT NOT NULL DEFAULT 0,
  result_json JSON NULL,
  error_text VARCHAR(1000) NULL,
  INDEX idx_agent_runs_name_started (agent_name, started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS agent_actions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  run_id INT NULL,
  agent_name VARCHAR(64) NOT NULL,
  action_type VARCHAR(64) NOT NULL,
  subject_type VARCHAR(64) NOT NULL,
  subject_id INT NULL,
  payload_json JSON NOT NULL,
  status ENUM('draft','approved','applied','rejected','rolled_back') NOT NULL DEFAULT 'draft',
  idempotency_key VARCHAR(128) NOT NULL UNIQUE,
  decided_by VARCHAR(255) NULL,
  decided_at DATETIME NULL,
  result_json JSON NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_agent_action_run FOREIGN KEY (run_id) REFERENCES agent_runs(id),
  INDEX idx_agent_actions_status (status),
  INDEX idx_agent_actions_agent (agent_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS agent_risk_signals (
  id INT AUTO_INCREMENT PRIMARY KEY,
  run_id INT NULL,
  user_id INT NOT NULL,
  risk_score INT NOT NULL,
  reasons_json JSON NOT NULL,
  status ENUM('open','reviewed','dismissed') NOT NULL DEFAULT 'open',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_agent_risk_run FOREIGN KEY (run_id) REFERENCES agent_runs(id),
  CONSTRAINT fk_agent_risk_user FOREIGN KEY (user_id) REFERENCES users(id),
  INDEX idx_agent_risk_status_score (status, risk_score)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS agent_config (
  agent_name VARCHAR(64) PRIMARY KEY,
  enabled TINYINT(1) NOT NULL DEFAULT 1,
  auto_apply TINYINT(1) NOT NULL DEFAULT 0,
  paused_until DATETIME NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT IGNORE INTO agent_config (agent_name, enabled, auto_apply) VALUES
  ('product_updater', 1, 0),
  ('risk_scanner', 1, 0),
  ('order_support', 1, 0),
  ('growth_merchandising', 1, 0);
