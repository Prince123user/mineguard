<?php
declare(strict_types=1);

function role_permissions_map(): array
{
    return [
        'Administrator' => [
            'manage_users' => true,
            'upload_data' => true,
            'view_risk' => true,
            'generate_reports' => true,
            'manage_models' => true,
        ],
        'Environmental / Compliance Officer' => [
            'manage_users' => false,
            'upload_data' => true,
            'view_risk' => true,
            'generate_reports' => true,
            'manage_models' => false,
        ],
        'Regulator / Inspector' => [
            'manage_users' => false,
            'upload_data' => false,
            'view_risk' => true,
            'generate_reports' => true,
            'manage_models' => false,
        ],
        'Management' => [
            'manage_users' => false,
            'upload_data' => false,
            'view_risk' => true,
            'generate_reports' => true,
            'manage_models' => false,
        ],
    ];
}

function user_can(string $permission): bool
{
    $role = $_SESSION['user_role'] ?? '';
    $map = role_permissions_map();
    return !empty($map[$role][$permission]);
}

function require_permission(string $permission): void
{
    if (!user_can($permission)) {
        http_response_code(403);
        echo 'Access denied.';
        exit;
    }
}
