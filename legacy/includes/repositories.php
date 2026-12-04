<?php
declare(strict_types=1);

function audit_log(string $action, ?string $entityType = null, ?string $entityId = null, ?array $meta = null): void
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return;
    }
    $stmt = $pdo->prepare(
        'INSERT INTO audit_logs (user_id, action, entity_type, entity_id, meta_json) VALUES (?, ?, ?, ?, ?)'
    );
    $stmt->execute([
        current_user_id(),
        $action,
        $entityType,
        $entityId,
        $meta ? json_encode($meta) : null,
    ]);
}

function thresholds_list(): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return [];
    }
    return $pdo->query('SELECT * FROM parameter_thresholds ORDER BY id')->fetchAll();
}

function sites_with_risk(): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return array_map(static function (array $s): array {
            return [
                'id' => (int) ($s['id'] ?? 0),
                'code' => (string) ($s['code'] ?? $s['id'] ?? ''),
                'name' => $s['name'],
                'region' => $s['region'],
                'lat' => $s['lat'],
                'lng' => $s['lng'],
                'risk_score' => $s['risk_score'],
                'risk_level' => $s['risk_level'],
                'top_factor' => $s['top_factor'],
            ];
        }, sample_sites());
    }

    $sql = <<<SQL
        SELECT s.id, s.code, s.name, s.region, s.lat, s.lng,
               p.final_score AS risk_score, p.risk_level, p.explanation_json
        FROM mining_sites s
        LEFT JOIN predictions p ON p.id = (
            SELECT id FROM predictions WHERE site_id = s.id ORDER BY created_at DESC LIMIT 1
        )
        ORDER BY p.final_score DESC, s.name
        SQL;
    $rows = $pdo->query($sql)->fetchAll();
    foreach ($rows as &$row) {
        $row['risk_score'] = $row['risk_score'] !== null ? (float) $row['risk_score'] : 0.0;
        $row['risk_level'] = $row['risk_level'] ?? 'Low';
        $row['top_factor'] = top_factor_from_explanation($row['explanation_json'] ?? null);
        unset($row['explanation_json']);
    }
    return $rows;
}

function site_by_code(string $code): ?array
{
    foreach (sites_with_risk() as $site) {
        if (($site['code'] ?? '') === $code) {
            return $site;
        }
    }
    return null;
}

function top_factor_from_explanation(?string $json): string
{
    if (!$json) {
        return '—';
    }
    $items = json_decode($json, true);
    if (!is_array($items) || $items === []) {
        return '—';
    }
    return (string) ($items[0]['name'] ?? '—');
}

function latest_prediction_for_site(int $siteId): ?array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return null;
    }
    $stmt = $pdo->prepare(
        'SELECT * FROM predictions WHERE site_id = ? ORDER BY created_at DESC LIMIT 1'
    );
    $stmt->execute([$siteId]);
    $row = $stmt->fetch();
    if (!$row) {
        return null;
    }
    $row['explanation'] = json_decode($row['explanation_json'] ?? '[]', true) ?: [];
    return $row;
}

function alerts_fetch(bool $includeResolved = true): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return sample_alerts();
    }
    $sql = 'SELECT a.*, s.name AS site_name, s.code AS site_code
            FROM alerts a JOIN mining_sites s ON s.id = a.site_id';
    if (!$includeResolved) {
        $sql .= ' WHERE a.resolved = 0';
    }
    $sql .= ' ORDER BY a.created_at DESC';
    $rows = $pdo->query($sql)->fetchAll();
    return array_map(static function (array $a): array {
        return [
            'id' => (int) $a['id'],
            'site_id' => (int) $a['site_id'],
            'site_code' => $a['site_code'],
            'site_name' => $a['site_name'],
            'severity' => $a['severity'],
            'title' => $a['title'],
            'detail' => $a['detail'] ?? '',
            'timestamp' => format_relative_time($a['created_at']),
            'acknowledged' => (bool) $a['acknowledged'],
            'resolved' => (bool) $a['resolved'],
        ];
    }, $rows);
}

function format_relative_time(string $datetime): string
{
    $ts = strtotime($datetime);
    if ($ts === false) {
        return $datetime;
    }
    $diff = time() - $ts;
    if ($diff < 86400) {
        return 'Today ' . date('H:i', $ts);
    }
    if ($diff < 172800) {
        return 'Yesterday';
    }
    return date('M j', $ts);
}

function open_alerts_count(): int
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return count(array_filter(sample_alerts(), fn ($a) => !$a['resolved']));
    }
    return (int) $pdo->query('SELECT COUNT(*) FROM alerts WHERE resolved = 0')->fetchColumn();
}

function alert_acknowledge(int $alertId): void
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return;
    }
    $pdo->prepare('UPDATE alerts SET acknowledged = 1 WHERE id = ?')->execute([$alertId]);
    audit_log('alert_acknowledge', 'alert', (string) $alertId);
}

function alert_mark_all_read(): void
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return;
    }
    $pdo->exec('UPDATE alerts SET acknowledged = 1 WHERE resolved = 0');
    audit_log('alerts_mark_all_read');
}

function alert_create(int $siteId, string $severity, string $title, string $detail, ?int $predictionId = null): void
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return;
    }
    $stmt = $pdo->prepare(
        'INSERT INTO alerts (site_id, prediction_id, severity, title, detail) VALUES (?, ?, ?, ?, ?)'
    );
    $stmt->execute([$siteId, $predictionId, $severity, $title, $detail]);
    audit_log('alert_created', 'alert', (string) $pdo->lastInsertId(), ['site_id' => $siteId, 'severity' => $severity]);
}

function dashboard_kpis(): array
{
    $sites = sites_with_risk();
    $highRisk = count(array_filter($sites, fn ($s) => ($s['risk_level'] ?? '') === 'High'));
    $pdo = mineguard_pdo();
    $forecastExceedances = 0;
    $sitesMonitored = count($sites);
    if ($pdo) {
        $sitesMonitored = (int) $pdo->query('SELECT COUNT(*) FROM mining_sites')->fetchColumn();
        $forecastExceedances = (int) $pdo->query(
            'SELECT COUNT(*) FROM forecasts WHERE exceedance_probability >= 0.70'
        )->fetchColumn();
    } else {
        $forecastExceedances = 5;
        $sitesMonitored = 12;
    }
    return [
        'sites_monitored' => $sitesMonitored,
        'high_risk_sites' => $highRisk,
        'forecast_exceedances' => $forecastExceedances,
        'open_alerts' => open_alerts_count(),
        'unacknowledged_alerts' => count(array_filter(alerts_fetch(false), fn ($a) => !$a['acknowledged'])),
    ];
}

function users_from_db(): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return sample_users();
    }
    $sql = 'SELECT u.name, r.name AS role, u.status,
            CASE WHEN r.name = "Administrator" OR r.name = "Regulator / Inspector" OR r.name = "Management"
                 THEN "All sites" ELSE "Sites 01 to 04" END AS assigned_sites
            FROM users u JOIN roles r ON r.id = u.role_id ORDER BY u.id';
    return $pdo->query($sql)->fetchAll();
}

function site_id_by_code(string $code): ?int
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return null;
    }
    $stmt = $pdo->prepare('SELECT id FROM mining_sites WHERE code = ?');
    $stmt->execute([$code]);
    $id = $stmt->fetchColumn();
    return $id !== false ? (int) $id : null;
}

function monitoring_insert(int $siteId, array $fields, string $source = 'manual'): int
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return 0;
    }
    $stmt = $pdo->prepare(
        'INSERT INTO monitoring_records (site_id, recorded_at, source, ph, tss_mg_l, turbidity_ntu, dissolved_oxygen, pm10, pm25, noise_db, tailings_level, rainfall_mm, raw_json)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'
    );
    $recordedAt = $fields['recorded_at'] ?? date('Y-m-d H:i:s');
    $stmt->execute([
        $siteId,
        $recordedAt,
        $source,
        $fields['ph'] ?? null,
        $fields['tss_mg_l'] ?? null,
        $fields['turbidity_ntu'] ?? null,
        $fields['dissolved_oxygen'] ?? null,
        $fields['pm10'] ?? null,
        $fields['pm25'] ?? null,
        $fields['noise_db'] ?? null,
        $fields['tailings_level'] ?? null,
        $fields['rainfall_mm'] ?? null,
        isset($fields['raw']) ? json_encode($fields['raw']) : null,
    ]);
    $id = (int) $pdo->lastInsertId();
    audit_log('monitoring_insert', 'monitoring_record', (string) $id, ['site_id' => $siteId]);
    return $id;
}

function prediction_insert(int $siteId, ?int $recordId, array $result): int
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return 0;
    }
    $stmt = $pdo->prepare(
        'INSERT INTO predictions (site_id, record_id, classifier_prob, lstm_exceedance_prob, final_score, risk_level, explanation_json)
         VALUES (?, ?, ?, ?, ?, ?, ?)'
    );
    $stmt->execute([
        $siteId,
        $recordId ?: null,
        $result['classifier_probability'] ?? null,
        $result['lstm_exceedance_probability'] ?? null,
        $result['final_score'] ?? null,
        $result['risk_level'] ?? 'Low',
        json_encode($result['top_factors'] ?? []),
    ]);
    return (int) $pdo->lastInsertId();
}

function forecasts_from_db(): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return [];
    }
    $sql = 'SELECT f.*, s.code AS site_code, s.name AS site_name
            FROM forecasts f JOIN mining_sites s ON s.id = f.site_id
            ORDER BY f.exceedance_probability DESC';
    return $pdo->query($sql)->fetchAll();
}

function models_from_db(): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return sample_models();
    }
    $rows = $pdo->query(
        "SELECT model_type, version_tag, metrics_json, deployed FROM model_versions WHERE model_type IN ('rf','dt','lr') ORDER BY FIELD(model_type,'rf','dt','lr')"
    )->fetchAll();
    $map = ['rf' => 'Random Forest', 'dt' => 'Decision Tree', 'lr' => 'Logistic Regression'];
    $tags = ['rf' => 'Main classifier', 'dt' => 'Rule-based', 'lr' => 'Baseline'];
    $out = [];
    foreach ($rows as $r) {
        $metrics = json_decode($r['metrics_json'] ?? '{}', true) ?: [];
        $type = $r['model_type'];
        $out[] = [
            'name' => $map[$type] ?? strtoupper($type),
            'tag' => $tags[$type] ?? '',
            'best' => (bool) $r['deployed'] && $type === 'rf',
            'accuracy' => (float) ($metrics['accuracy'] ?? 0),
            'precision' => (float) ($metrics['precision'] ?? $metrics['accuracy'] ?? 0),
            'recall' => (float) ($metrics['recall'] ?? $metrics['accuracy'] ?? 0),
            'f1' => (float) ($metrics['f1'] ?? 0),
            'roc_auc' => (float) ($metrics['roc_auc'] ?? 0),
        ];
    }
    return $out ?: sample_models();
}

function monitoring_history_for_site(int $siteId, int $limit = 20): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return [];
    }
    $stmt = $pdo->prepare(
        'SELECT recorded_at, source, ph, tss_mg_l, turbidity_ntu, pm10, tailings_level, rainfall_mm
         FROM monitoring_records WHERE site_id = ? ORDER BY recorded_at DESC LIMIT ?'
    );
    $stmt->bindValue(1, $siteId, PDO::PARAM_INT);
    $stmt->bindValue(2, $limit, PDO::PARAM_INT);
    $stmt->execute();
    return $stmt->fetchAll();
}

function inspections_for_site(int $siteId): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return [];
    }
    $stmt = $pdo->prepare(
        'SELECT inspected_at, result FROM inspections WHERE site_id = ? ORDER BY inspected_at DESC'
    );
    $stmt->execute([$siteId]);
    return $stmt->fetchAll();
}

function violations_for_site(int $siteId): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return [];
    }
    $stmt = $pdo->prepare(
        'SELECT violation_date, parameter, description, corrective_action_status
         FROM violations WHERE site_id = ? ORDER BY violation_date DESC'
    );
    $stmt->execute([$siteId]);
    return $stmt->fetchAll();
}

function forecast_upsert(int $siteId, string $parameter, float $exceedanceProb, array $series): void
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return;
    }
    $pdo->prepare('DELETE FROM forecasts WHERE site_id = ? AND parameter = ?')->execute([$siteId, $parameter]);
    $stmt = $pdo->prepare(
        'INSERT INTO forecasts (site_id, parameter, horizon_days, exceedance_probability, series_json) VALUES (?, ?, 7, ?, ?)'
    );
    $stmt->execute([$siteId, $parameter, $exceedanceProb, json_encode(['points' => $series])]);
}

function sync_model_metrics_from_json(string $jsonPath): bool
{
    if (!is_file($jsonPath)) {
        return false;
    }
    $data = json_decode((string) file_get_contents($jsonPath), true);
    if (!is_array($data)) {
        return false;
    }
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return false;
    }
    $map = ['rf' => 'rf', 'dt' => 'dt', 'lr' => 'lr', 'lstm' => 'lstm'];
    foreach ($map as $key => $type) {
        if (empty($data[$key])) {
            continue;
        }
        $metrics = json_encode($data[$key]);
        $idStmt = $pdo->prepare('SELECT id FROM model_versions WHERE model_type = ? ORDER BY id DESC LIMIT 1');
        $idStmt->execute([$type]);
        $versionId = $idStmt->fetchColumn();
        if ($versionId === false) {
            continue;
        }
        $pdo->prepare('UPDATE model_versions SET metrics_json = ? WHERE id = ?')->execute([$metrics, (int) $versionId]);
    }
    audit_log('model_metrics_sync', 'model_versions', null, ['path' => $jsonPath]);
    return true;
}

function lstm_metrics_from_db(): array
{
    $pdo = mineguard_pdo();
    if (!$pdo) {
        return ['rmse' => 4.2, 'mae' => 3.1];
    }
    $row = $pdo->query("SELECT metrics_json FROM model_versions WHERE model_type = 'lstm' ORDER BY id DESC LIMIT 1")->fetch();
    $m = json_decode($row['metrics_json'] ?? '{}', true) ?: [];
    return ['rmse' => (float) ($m['rmse'] ?? 4.2), 'mae' => (float) ($m['mae'] ?? 3.1)];
}
