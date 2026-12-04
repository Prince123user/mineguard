<?php
declare(strict_types=1);

/**
 * Calls the Python ML service (Flask/FastAPI). Falls back to mock fusion if unavailable.
 */
function mineguard_predict_risk(array $payload): array
{
    global $config;
    $url = rtrim($config['ml_service_url'], '/') . '/predict/risk';

    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [
            CURLOPT_POST => true,
            CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
            CURLOPT_POSTFIELDS => json_encode($payload),
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => 5,
        ]);
        $body = curl_exec($ch);
        $code = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);
        if ($code === 200 && is_string($body)) {
            $decoded = json_decode($body, true);
            if (is_array($decoded)) {
                if (isset($decoded['top_factors']) && !isset($decoded['top_factors'][0]['name'])) {
                    // normalize if needed
                }
                $decoded['classifier_probability'] = $decoded['classifier_probability'] ?? $decoded['classifier_prob'] ?? null;
                $decoded['lstm_exceedance_probability'] = $decoded['lstm_exceedance_probability'] ?? $decoded['lstm_prob'] ?? null;
                return $decoded;
            }
        }
    }

    $classifier = 0.79;
    $lstm = 0.88;
    $final = fuse_risk_score($classifier, $lstm, $config);
    return [
        'risk_level' => risk_level_from_score($final, $config),
        'final_score' => $final,
        'classifier_probability' => $classifier,
        'lstm_exceedance_probability' => $lstm,
        'top_factors' => sample_shap_factors(),
        'source' => 'mock_fallback',
    ];
}
