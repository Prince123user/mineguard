<?php
declare(strict_types=1);

function sample_sites(): array
{
    return [
        ['id' => 1, 'code' => '01', 'name' => 'Mine Site 01', 'region' => 'North', 'risk_score' => 0.82, 'risk_level' => 'High', 'top_factor' => 'Total suspended solids', 'lat' => 16.45, 'lng' => 120.55],
        ['id' => 2, 'code' => '02', 'name' => 'Mine Site 02', 'region' => 'East', 'risk_score' => 0.76, 'risk_level' => 'High', 'top_factor' => 'Tailings level', 'lat' => 16.62, 'lng' => 121.02],
        ['id' => 3, 'code' => '03', 'name' => 'Mine Site 03', 'region' => 'South', 'risk_score' => 0.55, 'risk_level' => 'Medium', 'top_factor' => 'Rainfall', 'lat' => 15.98, 'lng' => 120.72],
        ['id' => 4, 'code' => '04', 'name' => 'Mine Site 04', 'region' => 'West', 'risk_score' => 0.48, 'risk_level' => 'Medium', 'top_factor' => 'PM10', 'lat' => 16.21, 'lng' => 119.88],
        ['id' => 5, 'code' => '05', 'name' => 'Mine Site 05', 'region' => 'Central', 'risk_score' => 0.32, 'risk_level' => 'Low', 'top_factor' => 'Past violations', 'lat' => 16.08, 'lng' => 120.35],
        ['id' => 6, 'code' => '06', 'name' => 'Mine Site 06', 'region' => 'North', 'risk_score' => 0.71, 'risk_level' => 'High', 'top_factor' => 'Tailings level', 'lat' => 16.51, 'lng' => 120.61],
    ];
}

function sample_alerts(): array
{
    return [
        ['id' => 1, 'site_id' => 1, 'site_name' => 'Mine Site 01', 'severity' => 'High', 'title' => 'TSS forecast to exceed limit within 7 days', 'detail' => 'LSTM predicts TSS above regulatory limit by day 5.', 'timestamp' => 'Today 09:12', 'acknowledged' => false, 'resolved' => false, 'risk_score' => 0.82],
        ['id' => 2, 'site_id' => 2, 'site_name' => 'Mine Site 02', 'severity' => 'High', 'title' => 'Risk class raised to High', 'detail' => 'Random Forest updated risk from Medium to High.', 'timestamp' => 'Today 08:40', 'acknowledged' => false, 'resolved' => false, 'risk_score' => 0.76],
        ['id' => 3, 'site_id' => 6, 'site_name' => 'Mine Site 06', 'severity' => 'High', 'title' => 'Tailings level above warning mark', 'detail' => 'Storage level exceeded internal warning threshold.', 'timestamp' => 'Yesterday', 'acknowledged' => true, 'resolved' => false, 'risk_score' => 0.71],
        ['id' => 4, 'site_id' => 3, 'site_name' => 'Mine Site 03', 'severity' => 'Medium', 'title' => 'Heavy rainfall flagged', 'detail' => '24h rainfall above seasonal norm.', 'timestamp' => 'Yesterday', 'acknowledged' => true, 'resolved' => false, 'risk_score' => 0.55],
        ['id' => 5, 'site_id' => 4, 'site_name' => 'Mine Site 04', 'severity' => 'Medium', 'title' => 'PM10 trending upward', 'detail' => 'Particulate readings increasing over 72 hours.', 'timestamp' => '2 days ago', 'acknowledged' => true, 'resolved' => false, 'risk_score' => 0.48],
        ['id' => 6, 'site_id' => 5, 'site_name' => 'Mine Site 05', 'severity' => 'Low', 'title' => 'Routine check completed', 'detail' => 'All parameters within limits.', 'timestamp' => '3 days ago', 'acknowledged' => true, 'resolved' => true, 'risk_score' => 0.32],
        ['id' => 7, 'site_id' => 1, 'site_name' => 'Mine Site 01', 'severity' => 'Medium', 'title' => 'Sampling gap detected', 'detail' => 'No upload for 48 hours.', 'timestamp' => '4 days ago', 'acknowledged' => true, 'resolved' => true, 'risk_score' => 0.82],
    ];
}

function sample_users(): array
{
    return [
        ['name' => 'User 01', 'role' => 'Administrator', 'assigned_sites' => 'All sites', 'status' => 'Active'],
        ['name' => 'User 02', 'role' => 'Environmental / Compliance Officer', 'assigned_sites' => 'Sites 01 to 04', 'status' => 'Active'],
        ['name' => 'User 03', 'role' => 'Regulator / Inspector', 'assigned_sites' => 'All sites', 'status' => 'Active'],
        ['name' => 'User 04', 'role' => 'Management', 'assigned_sites' => 'All sites', 'status' => 'Invited'],
    ];
}

function sample_models(): array
{
    return [
        ['name' => 'Random Forest', 'tag' => 'Main classifier', 'best' => true, 'accuracy' => 0.90, 'precision' => 0.89, 'recall' => 0.91, 'f1' => 0.90, 'roc_auc' => 0.95],
        ['name' => 'Decision Tree', 'tag' => 'Rule-based', 'best' => false, 'accuracy' => 0.82, 'precision' => 0.81, 'recall' => 0.83, 'f1' => 0.82, 'roc_auc' => 0.86],
        ['name' => 'Logistic Regression', 'tag' => 'Baseline', 'best' => false, 'accuracy' => 0.78, 'precision' => 0.77, 'recall' => 0.76, 'f1' => 0.76, 'roc_auc' => 0.84],
    ];
}

function sample_shap_factors(): array
{
    return [
        ['name' => 'TSS trend', 'value' => 0.31],
        ['name' => 'Rainfall', 'value' => 0.22],
        ['name' => 'Tailings level', 'value' => 0.17],
        ['name' => 'Past violations', 'value' => 0.12],
        ['name' => 'PM10', 'value' => 0.06],
    ];
}

function sample_tss_chart(): array
{
    return [
        ['day' => 'D-6', 'actual' => 42, 'forecast' => null, 'limit' => 50],
        ['day' => 'D-5', 'actual' => 44, 'forecast' => null, 'limit' => 50],
        ['day' => 'D-4', 'actual' => 46, 'forecast' => null, 'limit' => 50],
        ['day' => 'D-3', 'actual' => 48, 'forecast' => null, 'limit' => 50],
        ['day' => 'D-2', 'actual' => 47, 'forecast' => null, 'limit' => 50],
        ['day' => 'D-1', 'actual' => 49, 'forecast' => null, 'limit' => 50],
        ['day' => 'Today', 'actual' => 51, 'forecast' => 51, 'limit' => 50],
        ['day' => '+1', 'actual' => null, 'forecast' => 54, 'limit' => 50],
        ['day' => '+2', 'actual' => null, 'forecast' => 56, 'limit' => 50],
        ['day' => '+3', 'actual' => null, 'forecast' => 58, 'limit' => 50],
        ['day' => '+4', 'actual' => null, 'forecast' => 59, 'limit' => 50],
        ['day' => '+5', 'actual' => null, 'forecast' => 61, 'limit' => 50],
        ['day' => '+6', 'actual' => null, 'forecast' => 62, 'limit' => 50],
        ['day' => '+7', 'actual' => null, 'forecast' => 63, 'limit' => 50],
    ];
}

function risk_level_from_score(float $score, array $config): string
{
    $lowMax = (float) ($config['risk_thresholds']['low_max'] ?? 0.40);
    $mediumMax = (float) ($config['risk_thresholds']['medium_max'] ?? 0.70);
    if ($score > $mediumMax) {
        return 'High';
    }
    if ($score >= $lowMax) {
        return 'Medium';
    }
    return 'Low';
}

function fuse_risk_score(float $classifierProb, float $lstmProb, array $config): float
{
    $w1 = (float) ($config['risk_weights']['classifier'] ?? 0.5);
    $w2 = (float) ($config['risk_weights']['lstm'] ?? 0.5);
    return round($w1 * $classifierProb + $w2 * $lstmProb, 2);
}
