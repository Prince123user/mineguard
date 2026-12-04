<?php
declare(strict_types=1);

require_once __DIR__ . '/ml_client.php';

function run_prediction_for_record(int $siteId, array $fields, ?int $recordId = null): array
{
    global $config;
    $payload = array_merge(['site_id' => $siteId], $fields);
    $result = mineguard_predict_risk($payload);
    $predictionId = prediction_insert($siteId, $recordId, $result);

    $level = $result['risk_level'] ?? 'Low';
    $final = (float) ($result['final_score'] ?? 0);
    $lstm = (float) ($result['lstm_exceedance_probability'] ?? 0);

    if ($level === 'High' || $lstm >= 0.7) {
        $title = $lstm >= 0.7
            ? 'Forecast exceedance probability elevated'
            : 'Risk class rated High after new data';
        alert_create(
            $siteId,
            $level === 'High' ? 'High' : 'Medium',
            $title,
            'Automated alert after prediction (score ' . number_format($final, 2) . ').',
            $predictionId ?: null
        );
    }

    if ($lstm >= 0.5) {
        forecast_upsert($siteId, 'TSS', $lstm, [
            ['day' => 'Today', 'forecast' => $fields['tss_mg_l'] ?? null],
            ['day' => '+7', 'forecast' => isset($fields['tss_mg_l']) ? (float) $fields['tss_mg_l'] * 1.15 : null],
        ]);
    }

    audit_log('prediction_run', 'prediction', (string) $predictionId, [
        'site_id' => $siteId,
        'risk_level' => $level,
        'source' => $result['source'] ?? 'ml_service',
    ]);

    return $result;
}
