<?php
declare(strict_types=1);

function e(?string $value): string
{
    return htmlspecialchars($value ?? '', ENT_QUOTES, 'UTF-8');
}

function risk_badge_class(string $level): string
{
    return match (strtolower($level)) {
        'high' => 'badge bg-danger-subtle text-danger-emphasis border border-danger-subtle',
        'medium' => 'badge bg-warning-subtle text-warning-emphasis border border-warning-subtle',
        default => 'badge bg-success-subtle text-success-emphasis border border-success-subtle',
    };
}

function current_user_role(): string
{
    return $_SESSION['user_role'] ?? 'Environmental / Compliance Officer';
}

function nav_items(): array
{
    $items = [
        ['href' => 'dashboard.php', 'label' => 'Dashboard'],
        ['href' => 'sites.php', 'label' => 'Mining Sites'],
    ];
    if (user_can('upload_data')) {
        $items[] = ['href' => 'upload.php', 'label' => 'Data Upload'];
    }
    $items[] = ['href' => 'forecasts.php', 'label' => 'Forecasts'];
    $items[] = ['href' => 'alerts.php', 'label' => 'Alerts', 'badge' => open_alerts_count()];
    if (user_can('generate_reports')) {
        $items[] = ['href' => 'reports.php', 'label' => 'Reports'];
    }
    $items[] = ['href' => 'models.php', 'label' => 'Model Comparison'];
    if (user_can('manage_users')) {
        $items[] = ['href' => 'users.php', 'label' => 'Users and Roles'];
    }
    return $items;
}

function find_site_by_code(string $code): ?array
{
    return site_by_code($code);
}
