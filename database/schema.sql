-- ============================================================
--  Crowd Management System — MySQL Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS crowd_management;
USE crowd_management;

-- --------------------------------------------------------
-- 1. Users
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(120)     NOT NULL,
    email       VARCHAR(180)     UNIQUE,
    qr_code     VARCHAR(64)      UNIQUE NOT NULL,
    is_valid    TINYINT(1)       NOT NULL DEFAULT 1,
    created_at  DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- --------------------------------------------------------
-- 2. Entries
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS entries (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT              NOT NULL,
    gate_id     VARCHAR(32)      NOT NULL DEFAULT 'GATE-A',
    entry_time  DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    exit_time   DATETIME         NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_entries_user    ON entries(user_id);
CREATE INDEX idx_entries_time    ON entries(entry_time);

-- --------------------------------------------------------
-- 3. Crowd Data
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS crowd_data (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    zone        VARCHAR(32)      NOT NULL,
    count       INT              NOT NULL DEFAULT 0,
    timestamp   DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_crowd_zone_time ON crowd_data(zone, timestamp);

-- --------------------------------------------------------
-- 4. Alerts
-- --------------------------------------------------------
CREATE TABLE IF NOT EXISTS alerts (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    type        ENUM('overcrowd','fraud','emergency','camera_fail') NOT NULL,
    message     TEXT             NOT NULL,
    zone        VARCHAR(32)      NULL,
    resolved    TINYINT(1)       NOT NULL DEFAULT 0,
    timestamp   DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_alerts_resolved ON alerts(resolved);

-- --------------------------------------------------------
-- Seed Data — Demo Users
-- --------------------------------------------------------
INSERT INTO users (name, email, qr_code, is_valid) VALUES
  ('Alice Sharma',  'alice@demo.com',  'QR-ALICE-001',  1),
  ('Bob Verma',     'bob@demo.com',    'QR-BOB-002',    1),
  ('Carol Nair',    'carol@demo.com',  'QR-CAROL-003',  1),
  ('Dave Singh',    'dave@demo.com',   'QR-DAVE-004',   0),
  ('Eve Menon',     'eve@demo.com',    'QR-EVE-005',    1),
  ('Frank Iyer',    'frank@demo.com',  'QR-FRANK-006',  1),
  ('Grace Pillai',  'grace@demo.com',  'QR-GRACE-007',  1),
  ('Hema Reddy',    'hema@demo.com',   'QR-HEMA-008',   1),
  ('Ivan Patel',    'ivan@demo.com',   'QR-IVAN-009',   1),
  ('Julia Rao',     'julia@demo.com',  'QR-JULIA-010',  1);
