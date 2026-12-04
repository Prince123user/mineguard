<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (isset($_POST['ack_id'])) {
        alert_acknowledge((int) $_POST['ack_id']);
    }
    if (isset($_POST['mark_all'])) {
        alert_mark_all_read();
    }
    header('Location: alerts.php?id=' . (int) ($_GET['id'] ?? $_POST['current_id'] ?? 0));
    exit;
}

$alerts = alerts_fetch(true);
$selectedId = (int) ($_GET['id'] ?? ($alerts[0]['id'] ?? 0));
$selected = null;
foreach ($alerts as $a) {
    if ($a['id'] === $selectedId) {
        $selected = $a;
        break;
    }
}
$selected ??= $alerts[0] ?? null;

ob_start();
?>
<div class="d-flex justify-content-between mb-4">
    <div><h1 class="h3 mb-1">Alerts</h1><p class="text-muted mb-0">Persisted in MySQL when connected</p></div>
    <form method="post"><input type="hidden" name="mark_all" value="1"><button class="btn btn-outline-secondary btn-sm">Mark all as read</button></form>
</div>
<div class="row g-3">
    <div class="col-lg-7">
        <div class="card">
            <?php foreach ($alerts as $alert): ?>
                <a href="alerts.php?id=<?= $alert['id'] ?>" class="d-block text-decoration-none text-dark border-bottom p-3 alert-row <?= $selected && $alert['id'] === $selected['id'] ? 'selected' : '' ?> <?= !$alert['acknowledged'] ? 'unread' : '' ?>">
                    <span class="<?= risk_badge_class($alert['severity']) ?>"><?= e($alert['severity']) ?></span>
                    <strong><?= e($alert['site_name']) ?></strong>
                    <div class="small text-muted"><?= e($alert['title']) ?></div>
                    <small class="text-muted"><?= e($alert['timestamp']) ?></small>
                </a>
            <?php endforeach; ?>
        </div>
    </div>
    <div class="col-lg-5">
        <?php if ($selected): ?>
        <div class="card p-3">
            <span class="<?= risk_badge_class($selected['severity']) ?>"><?= e($selected['severity']) ?></span>
            <h2 class="h5 mt-2"><?= e($selected['title']) ?></h2>
            <p class="text-muted small"><?= e($selected['timestamp']) ?></p>
            <p><?= e($selected['detail']) ?></p>
            <form method="post" class="d-flex gap-2">
                <input type="hidden" name="current_id" value="<?= $selected['id'] ?>">
                <input type="hidden" name="ack_id" value="<?= $selected['id'] ?>">
                <button class="btn btn-primary btn-sm" style="background:#0f766e;border-color:#0f766e" <?= $selected['acknowledged'] ? 'disabled' : '' ?>>Acknowledge</button>
                <a href="site.php?id=<?= e($selected['site_code'] ?? str_pad((string)$selected['site_id'], 2, '0', STR_PAD_LEFT)) ?>" class="btn btn-outline-secondary btn-sm">Open site</a>
            </form>
        </div>
        <?php endif; ?>
    </div>
</div>
<?php
render_page('Alerts', 'Home / Alerts', ob_get_clean());
