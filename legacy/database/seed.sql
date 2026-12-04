-- Demo data for MineGuard (run after schema.sql + parameter_thresholds.sql)
USE mineguard;

-- Default password for all demo users: MineGuard123!
SET @pwd = '$2y$10$I9sGCkuQWFasDISBTE1SkOANS9N2QrSaawRsdukgpXo09MKJtfsY2';

INSERT INTO users (name, email, password_hash, role_id, status) VALUES
    ('User 01 Admin', 'admin@mineguard.local', @pwd, 1, 'Active'),
    ('User 02 Officer', 'officer@mineguard.local', @pwd, 2, 'Active'),
    ('User 03 Inspector', 'inspector@mineguard.local', @pwd, 3, 'Active'),
    ('User 04 Management', 'mgmt@mineguard.local', @pwd, 4, 'Invited')
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT INTO mining_sites (code, name, region, mine_type, lat, lng) VALUES
    ('01', 'Mine Site 01', 'North', 'Open pit', 16.4500000, 120.5500000),
    ('02', 'Mine Site 02', 'East', 'Underground', 16.6200000, 121.0200000),
    ('03', 'Mine Site 03', 'South', 'Open pit', 15.9800000, 120.7200000),
    ('04', 'Mine Site 04', 'West', 'Quarry', 16.2100000, 119.8800000),
    ('05', 'Mine Site 05', 'Central', 'Open pit', 16.0800000, 120.3500000),
    ('06', 'Mine Site 06', 'North', 'Tailings facility', 16.5100000, 120.6100000)
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT INTO user_site_assignments (user_id, site_id)
SELECT u.id, s.id FROM users u CROSS JOIN mining_sites s
WHERE u.email = 'officer@mineguard.local' AND s.code IN ('01','02','03','04')
ON DUPLICATE KEY UPDATE user_id = user_id;

INSERT INTO model_versions (model_type, version_tag, metrics_json, artifact_path, deployed) VALUES
    ('rf', 'rf-v1-demo', '{"accuracy":0.90,"f1":0.90,"roc_auc":0.95}', 'models/rf.joblib', 1),
    ('dt', 'dt-v1-demo', '{"accuracy":0.82,"f1":0.82}', 'models/dt.joblib', 0),
    ('lr', 'lr-v1-demo', '{"accuracy":0.78,"f1":0.76}', 'models/lr.joblib', 0),
    ('lstm', 'lstm-v1-demo', '{"rmse":4.2,"mae":3.1}', 'models/lstm.keras', 1);

INSERT INTO monitoring_records (site_id, recorded_at, source, ph, tss_mg_l, turbidity_ntu, pm10, tailings_level, rainfall_mm)
SELECT id, NOW() - INTERVAL 1 DAY, 'manual', 7.2, 49.0, 12.0, 80.0, 72.0, 15.0 FROM mining_sites WHERE code = '01';

INSERT INTO predictions (site_id, record_id, model_version_id, classifier_prob, lstm_exceedance_prob, final_score, risk_level, explanation_json)
SELECT s.id, NULL, (SELECT id FROM model_versions WHERE model_type = 'rf' LIMIT 1),
    0.79, 0.88, 0.82, 'High',
    '[{"name":"TSS trend","value":0.31},{"name":"Rainfall","value":0.22},{"name":"Tailings level","value":0.17}]'
FROM mining_sites s WHERE s.code = '01';

INSERT INTO predictions (site_id, classifier_prob, lstm_exceedance_prob, final_score, risk_level, explanation_json)
SELECT s.id, 0.74, 0.78, 0.76, 'High', '[{"name":"Tailings level","value":0.28}]' FROM mining_sites s WHERE s.code = '02';

INSERT INTO predictions (site_id, classifier_prob, lstm_exceedance_prob, final_score, risk_level, explanation_json)
SELECT s.id, 0.52, 0.58, 0.55, 'Medium', '[{"name":"Rainfall","value":0.25}]' FROM mining_sites s WHERE s.code = '03';

INSERT INTO predictions (site_id, classifier_prob, lstm_exceedance_prob, final_score, risk_level, explanation_json)
SELECT s.id, 0.45, 0.51, 0.48, 'Medium', '[{"name":"PM10","value":0.21}]' FROM mining_sites s WHERE s.code = '04';

INSERT INTO predictions (site_id, classifier_prob, lstm_exceedance_prob, final_score, risk_level, explanation_json)
SELECT s.id, 0.30, 0.34, 0.32, 'Low', '[{"name":"Past violations","value":0.10}]' FROM mining_sites s WHERE s.code = '05';

INSERT INTO predictions (site_id, classifier_prob, lstm_exceedance_prob, final_score, risk_level, explanation_json)
SELECT s.id, 0.68, 0.74, 0.71, 'High', '[{"name":"Tailings level","value":0.26}]' FROM mining_sites s WHERE s.code = '06';

INSERT INTO alerts (site_id, severity, title, detail, acknowledged, resolved, created_at)
SELECT s.id, 'High', 'TSS forecast to exceed limit within 7 days', 'LSTM predicts exceedance by day 5.', 0, 0, NOW() - INTERVAL 2 HOUR
FROM mining_sites s WHERE s.code = '01';

INSERT INTO alerts (site_id, severity, title, detail, acknowledged, resolved, created_at)
SELECT s.id, 'High', 'Risk class raised to High', 'Classifier updated risk to High.', 0, 0, NOW() - INTERVAL 3 HOUR
FROM mining_sites s WHERE s.code = '02';

INSERT INTO alerts (site_id, severity, title, detail, acknowledged, resolved, created_at)
SELECT s.id, 'High', 'Tailings level above warning mark', 'Level exceeded internal warning threshold.', 1, 0, NOW() - INTERVAL 1 DAY
FROM mining_sites s WHERE s.code = '06';

INSERT INTO forecasts (site_id, parameter, horizon_days, exceedance_probability, series_json)
SELECT id, 'TSS', 7, 0.88, '{"points":[{"day":"Today","actual":51,"forecast":51},{"day":"+7","forecast":63}]}'
FROM mining_sites WHERE code = '01';

INSERT INTO inspections (site_id, inspected_at, result)
SELECT id, CURDATE() - INTERVAL 14 DAY, 'Minor sediment control findings; corrective plan submitted.'
FROM mining_sites WHERE code = '01';

INSERT INTO violations (site_id, violation_date, parameter, description, corrective_action_status)
SELECT id, CURDATE() - INTERVAL 180 DAY, 'TSS', 'Historical exceedance during heavy rain event.', 'Closed'
FROM mining_sites WHERE code = '01';

INSERT INTO violations (site_id, violation_date, parameter, description, corrective_action_status)
SELECT id, CURDATE() - INTERVAL 90 DAY, 'PM10', 'Dust mitigation upgrade required.', 'In progress'
FROM mining_sites WHERE code = '04';
