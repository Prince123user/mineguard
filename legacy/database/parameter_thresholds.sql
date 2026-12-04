-- Run after schema.sql
USE mineguard;

CREATE TABLE IF NOT EXISTS parameter_thresholds (
    id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    parameter_key VARCHAR(32) NOT NULL UNIQUE,
    label VARCHAR(120) NOT NULL,
    unit VARCHAR(32),
    min_value DECIMAL(12, 4) NULL,
    max_value DECIMAL(12, 4) NULL,
    required TINYINT(1) NOT NULL DEFAULT 0,
    notes VARCHAR(255)
);

INSERT INTO parameter_thresholds (parameter_key, label, unit, min_value, max_value, required, notes) VALUES
    ('ph', 'pH', 'pH', 6.0, 9.0, 1, 'Example DENR/EMB-style surface water range'),
    ('tss_mg_l', 'Total suspended solids', 'mg/L', NULL, 50, 1, 'Regulatory limit example for demo'),
    ('turbidity_ntu', 'Turbidity', 'NTU', NULL, 50, 0, NULL),
    ('dissolved_oxygen', 'Dissolved oxygen', 'mg/L', 5.0, NULL, 0, NULL),
    ('pm10', 'PM10', 'µg/m³', NULL, 150, 0, 'Clean Air Act illustrative limit'),
    ('pm25', 'PM2.5', 'µg/m³', NULL, 75, 0, NULL),
    ('noise_db', 'Noise level', 'dB', NULL, 85, 0, NULL),
    ('tailings_level', 'Tailings dam level', '%', NULL, 90, 0, 'Internal warning example'),
    ('rainfall_mm', 'Rainfall (24h)', 'mm', NULL, 200, 0, NULL)
ON DUPLICATE KEY UPDATE label = VALUES(label);
