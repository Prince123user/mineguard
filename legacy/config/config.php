<?php
declare(strict_types=1);

return [
    'app_name' => 'MineGuard',
    'app_tagline' => 'Compliance Risk System',
    'disclaimer' => 'Decision support only. Not a legal finding.',
    'ml_service_url' => getenv('MINEGUARD_ML_URL') ?: 'http://127.0.0.1:5000',
    'risk_weights' => ['classifier' => 0.5, 'lstm' => 0.5],
    'risk_thresholds' => ['low_max' => 0.40, 'medium_max' => 0.70],
];
