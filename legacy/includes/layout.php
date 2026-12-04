<?php
declare(strict_types=1);

/** @var array $config */
/** @var string $pageTitle */
/** @var string $breadcrumb */
/** @var string $content */

$appName = $config['app_name'];
$current = basename($_SERVER['PHP_SELF'] ?? '');
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?= e($pageTitle) ?> — <?= e($appName) ?></title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="assets/css/app.css" rel="stylesheet">
</head>
<body>
<div class="app-shell d-flex min-vh-100">
    <aside class="sidebar text-white p-3 d-flex flex-column">
        <div class="brand mb-4 pb-3 border-bottom border-secondary">
            <div class="d-flex align-items-center gap-2">
                <div class="brand-mark">MG</div>
                <div>
                    <div class="fw-bold"><?= e($appName) ?></div>
                    <small class="text-secondary"><?= e($config['app_tagline']) ?></small>
                </div>
            </div>
        </div>
        <nav class="nav flex-column gap-1 flex-grow-1">
            <?php foreach (nav_items() as $item): ?>
                <?php
                $active = $current === $item['href']
                    || ($item['href'] === 'sites.php' && $current === 'site.php');
                ?>
                <a class="nav-link sidebar-link <?= $active ? 'active' : '' ?>" href="<?= e($item['href']) ?>">
                    <span><?= e($item['label']) ?></span>
                    <?php if (!empty($item['badge'])): ?>
                        <span class="badge rounded-pill bg-danger"><?= (int) $item['badge'] ?></span>
                    <?php endif; ?>
                </a>
            <?php endforeach; ?>
        </nav>
        <p class="small text-secondary mb-0 mt-3"><?= e($config['disclaimer']) ?></p>
    </aside>
    <div class="flex-grow-1 d-flex flex-column min-w-0">
        <header class="top-bar bg-white border-bottom px-4 py-3 d-flex justify-content-between align-items-center">
            <div class="text-muted small"><?= e($breadcrumb) ?></div>
            <div class="d-flex align-items-center gap-2">
                <span class="role-pill badge rounded-pill"><?= e(current_user_name()) ?> · <?= e(current_user_role()) ?></span>
                <a href="logout.php" class="btn btn-sm btn-outline-secondary">Logout</a>
            </div>
        </header>
        <main class="page-content p-4">
            <?= $content ?>
        </main>
    </div>
</div>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
<?php if (!empty($extraScripts)) {
    echo $extraScripts;
} ?>
</body>
</html>
