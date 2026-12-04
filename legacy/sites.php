<?php
declare(strict_types=1);
require __DIR__ . '/includes/bootstrap.php';

$sites = sites_with_risk();
ob_start();
?>
<div class="mb-4">
    <h1 class="h3 mb-1">Mining Sites</h1>
    <p class="text-muted mb-0">Data from <?= mineguard_pdo() ? 'MySQL' : 'sample data' ?></p>
</div>
<div class="card p-3">
    <div class="table-responsive">
        <table class="table align-middle">
            <thead><tr><th>Site</th><th>Region</th><th>Risk score</th><th>Top factor</th><th></th></tr></thead>
            <tbody>
            <?php foreach ($sites as $site): ?>
                <tr>
                    <td><a href="site.php?id=<?= e($site['code']) ?>"><?= e($site['name']) ?></a></td>
                    <td><?= e($site['region'] ?? '') ?></td>
                    <td><span class="<?= risk_badge_class($site['risk_level']) ?>"><?= e($site['risk_level']) ?></span> <?= number_format((float) $site['risk_score'], 2) ?></td>
                    <td><?= e($site['top_factor']) ?></td>
                    <td class="text-end"><a href="site.php?id=<?= e($site['code']) ?>">Open ›</a></td>
                </tr>
            <?php endforeach; ?>
            </tbody>
        </table>
    </div>
</div>
<?php
render_page('Mining Sites', 'Mining Sites', ob_get_clean());
