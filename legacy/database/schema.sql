-- MineGuard schema (MySQL / MariaDB via XAMPP)
-- Entities from System Concept §12

CREATE DATABASE IF NOT EXISTS mineguard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE mineguard;

CREATE TABLE roles (
    id TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(64) NOT NULL UNIQUE
);

CREATE TABLE users (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role_id TINYINT UNSIGNED NOT NULL,
    status ENUM('Active', 'Invited', 'Disabled') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (role_id) REFERENCES roles(id)
);

CREATE TABLE mining_sites (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(16) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    region VARCHAR(64),
    mine_type VARCHAR(64),
    lat DECIMAL(10, 7),
    lng DECIMAL(10, 7),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE user_site_assignments (
    user_id INT UNSIGNED NOT NULL,
    site_id INT UNSIGNED NOT NULL,
    PRIMARY KEY (user_id, site_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (site_id) REFERENCES mining_sites(id)
);

CREATE TABLE monitoring_records (
    id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED NOT NULL,
    recorded_at DATETIME NOT NULL,
    source ENUM('upload', 'manual', 'sensor') NOT NULL DEFAULT 'manual',
    ph DECIMAL(5, 2),
    tss_mg_l DECIMAL(10, 3),
    turbidity_ntu DECIMAL(10, 3),
    dissolved_oxygen DECIMAL(6, 2),
    pm10 DECIMAL(10, 3),
    pm25 DECIMAL(10, 3),
    noise_db DECIMAL(6, 2),
    tailings_level DECIMAL(10, 3),
    rainfall_mm DECIMAL(8, 2),
    raw_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES mining_sites(id),
    INDEX idx_site_time (site_id, recorded_at)
);

CREATE TABLE inspections (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED NOT NULL,
    inspected_at DATE NOT NULL,
    result TEXT,
    inspector_id INT UNSIGNED,
    FOREIGN KEY (site_id) REFERENCES mining_sites(id),
    FOREIGN KEY (inspector_id) REFERENCES users(id)
);

CREATE TABLE violations (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED NOT NULL,
    violation_date DATE NOT NULL,
    parameter VARCHAR(64),
    description TEXT,
    corrective_action_status VARCHAR(64),
    FOREIGN KEY (site_id) REFERENCES mining_sites(id)
);

CREATE TABLE permits (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED NOT NULL,
    permit_type VARCHAR(64),
    ecc_condition_status VARCHAR(64),
    expires_at DATE,
    FOREIGN KEY (site_id) REFERENCES mining_sites(id)
);

CREATE TABLE model_versions (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    model_type ENUM('rf', 'dt', 'lr', 'lstm') NOT NULL,
    version_tag VARCHAR(64) NOT NULL,
    metrics_json JSON,
    artifact_path VARCHAR(255),
    deployed TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE predictions (
    id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED NOT NULL,
    record_id BIGINT UNSIGNED,
    model_version_id INT UNSIGNED,
    classifier_prob DECIMAL(5, 4),
    lstm_exceedance_prob DECIMAL(5, 4),
    final_score DECIMAL(5, 4),
    risk_level ENUM('Low', 'Medium', 'High') NOT NULL,
    explanation_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES mining_sites(id),
    FOREIGN KEY (record_id) REFERENCES monitoring_records(id),
    FOREIGN KEY (model_version_id) REFERENCES model_versions(id)
);

CREATE TABLE forecasts (
    id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED NOT NULL,
    parameter VARCHAR(32) NOT NULL,
    horizon_days TINYINT UNSIGNED NOT NULL,
    exceedance_probability DECIMAL(5, 4),
    series_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES mining_sites(id)
);

CREATE TABLE alerts (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED NOT NULL,
    prediction_id BIGINT UNSIGNED,
    severity ENUM('Low', 'Medium', 'High') NOT NULL,
    title VARCHAR(255) NOT NULL,
    detail TEXT,
    acknowledged TINYINT(1) NOT NULL DEFAULT 0,
    resolved TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES mining_sites(id),
    FOREIGN KEY (prediction_id) REFERENCES predictions(id)
);

CREATE TABLE reports (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    site_id INT UNSIGNED,
    title VARCHAR(255) NOT NULL,
    format ENUM('PDF', 'Excel') NOT NULL,
    file_path VARCHAR(255),
    generated_by INT UNSIGNED,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES mining_sites(id),
    FOREIGN KEY (generated_by) REFERENCES users(id)
);

CREATE TABLE audit_logs (
    id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    user_id INT UNSIGNED,
    action VARCHAR(128) NOT NULL,
    entity_type VARCHAR(64),
    entity_id VARCHAR(64),
    meta_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

INSERT INTO roles (name) VALUES
    ('Administrator'),
    ('Environmental / Compliance Officer'),
    ('Regulator / Inspector'),
    ('Management');
