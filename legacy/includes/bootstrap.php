<?php
declare(strict_types=1);

session_start();

$config = require __DIR__ . '/../config/config.php';
require_once __DIR__ . '/../config/database.php';
require_once __DIR__ . '/sample_data.php';
require_once __DIR__ . '/repositories.php';
require_once __DIR__ . '/permissions.php';
require_once __DIR__ . '/auth.php';
require_once __DIR__ . '/helpers.php';

auth_require_login();

function render_page(string $pageTitle, string $breadcrumb, string $content, string $extraScripts = ''): void
{
    global $config;
    require __DIR__ . '/layout.php';
}
